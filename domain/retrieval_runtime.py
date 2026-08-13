"""Deterministic safety controls around model-requested retrieval calls."""

from __future__ import annotations

import hashlib
import json
import re
from collections import OrderedDict
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RetrieveArgs(BaseModel):
    """Strict tool arguments; valid JSON is not the same as safe input."""

    query: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=8, ge=1, le=20)
    document_type: Literal["policy", "job", "course", "all"] = "all"

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        normalized = re.sub(r"\s+", " ", value).strip()
        if not normalized:
            raise ValueError("query must contain visible characters")
        return normalized


@dataclass(frozen=True, slots=True)
class GuardDecision:
    allowed: bool
    fingerprint: str
    reason: str
    cached_payload: dict | None = None


class RetrievalCallGuard:
    """Bounded per-thread cache plus an empty-result circuit breaker.

    The runtime, rather than a prompt, prevents identical no-progress calls.
    It intentionally stores only fingerprints and tool results, never raw queries.
    """

    def __init__(self, *, max_threads: int = 256, max_calls_per_thread: int = 16):
        self.max_threads = max_threads
        self.max_calls_per_thread = max_calls_per_thread
        self._calls: OrderedDict[str, OrderedDict[str, dict]] = OrderedDict()
        self._empty_streaks: dict[str, int] = {}

    @staticmethod
    def fingerprint(args: RetrieveArgs) -> str:
        canonical = json.dumps(args.model_dump(), ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    def check(self, thread_id: str, args: RetrieveArgs) -> GuardDecision:
        fingerprint = self.fingerprint(args)
        calls = self._calls.get(thread_id)
        if calls and fingerprint in calls:
            return GuardDecision(
                allowed=False,
                fingerprint=fingerprint,
                reason="duplicate_call_cached",
                cached_payload=dict(calls[fingerprint]),
            )
        if self._empty_streaks.get(thread_id, 0) >= 2:
            return GuardDecision(
                allowed=False,
                fingerprint=fingerprint,
                reason="empty_result_circuit_open",
            )
        return GuardDecision(True, fingerprint, "new_call")

    def record(self, thread_id: str, fingerprint: str, payload: dict, *, empty: bool) -> None:
        calls = self._calls.setdefault(thread_id, OrderedDict())
        calls[fingerprint] = dict(payload)
        calls.move_to_end(fingerprint)
        while len(calls) > self.max_calls_per_thread:
            calls.popitem(last=False)
        self._calls.move_to_end(thread_id)
        while len(self._calls) > self.max_threads:
            removed_thread, _ = self._calls.popitem(last=False)
            self._empty_streaks.pop(removed_thread, None)
        self._empty_streaks[thread_id] = self._empty_streaks.get(thread_id, 0) + 1 if empty else 0

    def clear(self, thread_id: str) -> None:
        self._calls.pop(thread_id, None)
        self._empty_streaks.pop(thread_id, None)
