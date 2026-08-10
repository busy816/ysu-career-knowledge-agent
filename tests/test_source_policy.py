from datetime import date

from domain.source_policy import apply_source_policy, classify_risk


def _hit(authority: str, score: float = 0.8, **metadata):
    return {
        "doc_id": f"{authority}-doc",
        "text": "就业协议演示资料",
        "score": score,
        "metadata": {"source_authority": authority, **metadata},
    }


def test_classifies_agreement_question_as_high_risk() -> None:
    assert classify_risk("就业协议签约信息如何修改？") == "high"
    assert classify_risk("如何准备技术面试？") == "normal"


def test_high_risk_question_requires_current_official_source() -> None:
    hits, decision = apply_source_policy(
        "三方协议如何解约？",
        [_hit("department")],
        today=date(2026, 8, 10),
    )

    assert hits == []
    assert decision.answerable is False
    assert decision.risk_level == "high"


def test_expired_source_is_removed() -> None:
    hits, decision = apply_source_policy(
        "就业协议如何提交？",
        [_hit("official", expires_at="2025-12-31")],
        today=date(2026, 8, 10),
    )

    assert hits == []
    assert decision.answerable is False


def test_official_source_allows_high_risk_answer() -> None:
    hits, decision = apply_source_policy(
        "就业协议如何提交？",
        [_hit("official", effective_date="2026-01-01", expires_at="2027-12-31")],
        today=date(2026, 8, 10),
    )

    assert len(hits) == 1
    assert decision.answerable is True
    assert decision.official_count == 1
    assert hits[0]["metadata"]["policy_score"] > 0


def test_low_score_source_is_rejected() -> None:
    hits, decision = apply_source_policy(
        "如何准备技术面试？",
        [_hit("official", score=0.1)],
        minimum_score=0.25,
        today=date(2026, 8, 10),
    )

    assert hits == []
    assert decision.answerable is False

