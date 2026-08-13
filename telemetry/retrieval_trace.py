"""Small privacy-aware tracing primitive for the retrieval pipeline."""

from __future__ import annotations

import hashlib
import json
import logging
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from typing import Callable, Iterator


@dataclass(frozen=True, slots=True)
class TraceEvent:
    trace_id: str
    stage: str
    status: str
    duration_ms: int
    query_hash: str
    item_count: int | None = None
    error_type: str | None = None


TraceSink = Callable[[TraceEvent], None]


def hash_query(query: str) -> str:
    normalized = " ".join(query.lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def json_log_sink(event: TraceEvent) -> None:
    logging.getLogger("ysu_agent.retrieval").info(
        json.dumps(asdict(event), ensure_ascii=False, sort_keys=True)
    )


class RetrievalTracer:
    def __init__(
        self,
        query: str,
        *,
        trace_id: str | None = None,
        sink: TraceSink = json_log_sink,
    ) -> None:
        self.trace_id = trace_id or uuid.uuid4().hex
        self.query_hash = hash_query(query)
        self.sink = sink

    @contextmanager
    def span(self, stage: str) -> Iterator[Callable[[int], None]]:
        started = time.perf_counter()
        count = 0

        def set_item_count(value: int) -> None:
            nonlocal count
            count = value

        try:
            yield set_item_count
        except Exception as exc:
            self.sink(
                TraceEvent(
                    self.trace_id,
                    stage,
                    "error",
                    int((time.perf_counter() - started) * 1000),
                    self.query_hash,
                    count,
                    type(exc).__name__,
                )
            )
            raise
        else:
            self.sink(
                TraceEvent(
                    self.trace_id,
                    stage,
                    "ok",
                    int((time.perf_counter() - started) * 1000),
                    self.query_hash,
                    count,
                )
            )
