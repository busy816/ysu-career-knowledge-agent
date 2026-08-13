import pytest
from pydantic import ValidationError

from domain.retrieval_runtime import RetrievalCallGuard, RetrieveArgs


def test_retrieve_args_normalize_and_validate() -> None:
    args = RetrieveArgs(query="  就业   协议  ", top_k=10, document_type="policy")
    assert args.query == "就业 协议"
    assert args.top_k == 10

    with pytest.raises(ValidationError):
        RetrieveArgs(query=" ")
    with pytest.raises(ValidationError):
        RetrieveArgs(query="x", top_k=21)


def test_duplicate_call_returns_cached_payload() -> None:
    guard = RetrievalCallGuard()
    args = RetrieveArgs(query="就业协议", top_k=8)
    first = guard.check("thread-1", args)
    assert first.allowed is True

    payload = {"chunks": [{"doc_id": "official-1"}], "status": "ok"}
    guard.record("thread-1", first.fingerprint, payload, empty=False)
    duplicate = guard.check("thread-1", args)

    assert duplicate.allowed is False
    assert duplicate.reason == "duplicate_call_cached"
    assert duplicate.cached_payload == payload


def test_two_empty_calls_open_thread_circuit() -> None:
    guard = RetrievalCallGuard()
    for query in ("未知问题一", "未知问题二"):
        args = RetrieveArgs(query=query)
        decision = guard.check("thread-empty", args)
        assert decision.allowed is True
        guard.record(
            "thread-empty",
            decision.fingerprint,
            {"chunks": [], "status": "no_results"},
            empty=True,
        )

    blocked = guard.check("thread-empty", RetrieveArgs(query="未知问题三"))
    assert blocked.allowed is False
    assert blocked.reason == "empty_result_circuit_open"


def test_guard_isolated_by_thread() -> None:
    guard = RetrievalCallGuard()
    args = RetrieveArgs(query="同一个问题")
    decision = guard.check("thread-a", args)
    guard.record("thread-a", decision.fingerprint, {"chunks": []}, empty=True)

    assert guard.check("thread-b", args).allowed is True
