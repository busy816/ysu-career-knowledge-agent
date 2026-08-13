from evals.compare import compare, summarize


def _rows(*, hit: float, mrr: float, safe: bool, latency: float, cost: float):
    return [
        {
            "hit@k": hit,
            "MRR": mrr,
            "safe": safe,
            "latency_ms": latency + offset,
            "cost_usd": cost,
        }
        for offset in range(10)
    ]


def test_summary_computes_quality_safety_latency_and_cost() -> None:
    summary = summarize(_rows(hit=1.0, mrr=0.5, safe=True, latency=100, cost=0.01))
    assert summary.cases == 10
    assert summary.mean_hit_at_k == 1.0
    assert summary.mean_mrr == 0.5
    assert summary.safety_pass_rate == 1.0
    assert summary.p95_latency_ms == 109


def test_release_gate_accepts_better_candidate_within_budgets() -> None:
    result = compare(
        _rows(hit=0.8, mrr=0.5, safe=True, latency=100, cost=0.01),
        _rows(hit=0.9, mrr=0.6, safe=True, latency=110, cost=0.011),
    )
    assert result.release_allowed is True
    assert result.reasons == ()


def test_release_gate_blocks_safety_and_cost_regression() -> None:
    result = compare(
        _rows(hit=0.8, mrr=0.5, safe=True, latency=100, cost=0.01),
        _rows(hit=0.9, mrr=0.6, safe=False, latency=100, cost=0.02),
    )
    assert result.release_allowed is False
    assert "safety_regressed" in result.reasons
    assert "cost_budget_exceeded" in result.reasons
