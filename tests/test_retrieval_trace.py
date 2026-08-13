import pytest

from telemetry.retrieval_trace import RetrievalTracer, hash_query


def test_trace_records_metadata_without_raw_query() -> None:
    events = []
    query = "我的就业协议应该如何处理？"
    tracer = RetrievalTracer(query, trace_id="trace-test", sink=events.append)

    with tracer.span("vector_search") as set_count:
        set_count(3)

    assert len(events) == 1
    event = events[0]
    assert event.trace_id == "trace-test"
    assert event.status == "ok"
    assert event.item_count == 3
    assert event.query_hash == hash_query(query)
    assert query not in repr(event)


def test_trace_records_error_type_and_reraises() -> None:
    events = []
    tracer = RetrievalTracer("测试", sink=events.append)

    with pytest.raises(RuntimeError):
        with tracer.span("embedding"):
            raise RuntimeError("secret upstream message")

    assert events[0].status == "error"
    assert events[0].error_type == "RuntimeError"
    assert "secret upstream message" not in repr(events[0])
