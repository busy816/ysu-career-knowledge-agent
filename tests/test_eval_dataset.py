from evals.datasets.schema import load_and_validate_jsonl


def test_ysu_demo_eval_dataset_is_valid() -> None:
    rows = load_and_validate_jsonl("evals/datasets/ysu_career_demo.jsonl")

    assert len(rows) == 6
    assert {row.item.difficulty for row in rows} == {"easy", "medium"}
    assert all(row.item.source_id for row in rows)
