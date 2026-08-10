"""Evidence policy for career-related answers.

The retrieval model still decides semantic relevance.  This module adds rules
that a vector similarity score cannot express: official sources outrank
community notes, expired notices are excluded, and high-risk questions require
at least one current official source.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Iterable

AUTHORITY_WEIGHTS = {
    "official": 1.0,
    "department": 0.8,
    "reference": 0.55,
    "community": 0.3,
}

HIGH_RISK_TERMS = {
    "就业协议",
    "三方协议",
    "违约",
    "解约",
    "档案",
    "户口",
    "截止日期",
    "签约",
    "劳动合同",
}


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    answerable: bool
    risk_level: str
    reason: str
    accepted_count: int
    official_count: int


def classify_risk(query: str) -> str:
    normalized = query.strip().lower()
    return "high" if any(term in normalized for term in HIGH_RISK_TERMS) else "normal"


def _parse_date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _is_current(metadata: dict[str, Any], today: date) -> bool:
    effective = _parse_date(metadata.get("effective_date"))
    expires = _parse_date(metadata.get("expires_at"))
    if effective and effective > today:
        return False
    return not expires or expires >= today


def _retrieval_score(hit: dict[str, Any]) -> float:
    raw = hit.get("score")
    if raw is None:
        raw = hit.get("similarity_score", 0.0)
    try:
        return max(0.0, min(float(raw), 1.0))
    except (TypeError, ValueError):
        return 0.0


def apply_source_policy(
    query: str,
    hits: Iterable[dict[str, Any]],
    *,
    today: date | None = None,
    minimum_score: float = 0.25,
    require_official_for_high_risk: bool = True,
) -> tuple[list[dict[str, Any]], PolicyDecision]:
    """Filter and order hits, returning an explicit refusal decision when needed."""

    current_date = today or date.today()
    accepted: list[dict[str, Any]] = []
    for original in hits:
        hit = dict(original)
        metadata = dict(hit.get("metadata") or {})
        if not _is_current(metadata, current_date):
            continue
        retrieval_score = _retrieval_score(hit)
        if retrieval_score < minimum_score:
            continue
        authority = str(metadata.get("source_authority", "reference")).lower()
        authority_weight = AUTHORITY_WEIGHTS.get(authority, AUTHORITY_WEIGHTS["reference"])
        metadata["source_authority"] = authority
        metadata["policy_score"] = round(0.75 * retrieval_score + 0.25 * authority_weight, 4)
        metadata["policy_current"] = True
        hit["metadata"] = metadata
        accepted.append(hit)

    accepted.sort(
        key=lambda item: float((item.get("metadata") or {}).get("policy_score", 0.0)),
        reverse=True,
    )
    risk_level = classify_risk(query)
    official_count = sum(
        1
        for hit in accepted
        if (hit.get("metadata") or {}).get("source_authority") == "official"
    )

    if not accepted:
        decision = PolicyDecision(
            False,
            risk_level,
            "没有达到相关性和时效要求的证据，系统应拒答或请用户补充信息。",
            0,
            0,
        )
        return [], decision
    if risk_level == "high" and require_official_for_high_risk and official_count == 0:
        decision = PolicyDecision(
            False,
            risk_level,
            "高风险就业问题缺少当前有效的官方来源，应转人工或提示查阅学校正式通知。",
            len(accepted),
            0,
        )
        return [], decision

    decision = PolicyDecision(
        True,
        risk_level,
        "证据通过相关性、时效性和来源权威性检查。",
        len(accepted),
        official_count,
    )
    return accepted, decision
