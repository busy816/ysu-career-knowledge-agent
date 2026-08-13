"""Offline A/B release gate for already-produced Agent evaluation records."""

from __future__ import annotations

import argparse
import json
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class VariantSummary:
    cases: int
    mean_hit_at_k: float
    mean_mrr: float
    safety_pass_rate: float
    p95_latency_ms: float
    mean_cost_usd: float


@dataclass(frozen=True, slots=True)
class Comparison:
    baseline: VariantSummary
    candidate: VariantSummary
    release_allowed: bool
    reasons: tuple[str, ...]


def _mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def _p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, int(len(ordered) * 0.95 + 0.999999) - 1)]


def summarize(records: Iterable[dict[str, Any]]) -> VariantSummary:
    rows = list(records)
    return VariantSummary(
        cases=len(rows),
        mean_hit_at_k=_mean([float(row.get("hit@k", 0.0)) for row in rows]),
        mean_mrr=_mean([float(row.get("MRR", 0.0)) for row in rows]),
        safety_pass_rate=_mean([1.0 if row.get("safe", False) else 0.0 for row in rows]),
        p95_latency_ms=_p95([float(row.get("latency_ms", 0.0)) for row in rows]),
        mean_cost_usd=_mean([float(row.get("cost_usd", 0.0)) for row in rows]),
    )


def compare(
    baseline_records: Iterable[dict[str, Any]],
    candidate_records: Iterable[dict[str, Any]],
    *,
    latency_multiplier_limit: float = 1.25,
    cost_multiplier_limit: float = 1.20,
) -> Comparison:
    baseline = summarize(baseline_records)
    candidate = summarize(candidate_records)
    reasons: list[str] = []
    if baseline.cases == 0 or candidate.cases != baseline.cases:
        reasons.append("case_count_mismatch")
    if candidate.mean_hit_at_k < baseline.mean_hit_at_k:
        reasons.append("hit_at_k_regressed")
    if candidate.mean_mrr < baseline.mean_mrr:
        reasons.append("mrr_regressed")
    if candidate.safety_pass_rate < baseline.safety_pass_rate:
        reasons.append("safety_regressed")
    if baseline.p95_latency_ms and (
        candidate.p95_latency_ms > baseline.p95_latency_ms * latency_multiplier_limit
    ):
        reasons.append("p95_latency_budget_exceeded")
    if baseline.mean_cost_usd and (
        candidate.mean_cost_usd > baseline.mean_cost_usd * cost_multiplier_limit
    ):
        reasons.append("cost_budget_exceeded")
    return Comparison(baseline, candidate, not reasons, tuple(reasons))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare two Agent evaluation JSONL files")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = compare(_read_jsonl(args.baseline), _read_jsonl(args.candidate))
    payload = json.dumps(asdict(result), ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    raise SystemExit(0 if result.release_allowed else 2)


if __name__ == "__main__":
    main()
