from pathlib import Path

from ingestion.source_metadata import extract_source_metadata, infer_source_authority


def test_infers_authority_from_directory() -> None:
    assert infer_source_authority(Path("data/official/notice.md")) == "official"
    assert infer_source_authority(Path("data/department/checklist.md")) == "department"
    assert infer_source_authority(Path("data/community/note.md")) == "community"


def test_front_matter_overrides_inferred_metadata() -> None:
    text = """---
source_authority: official
effective_date: 2026-01-01
expires_at: 2027-12-31
department: demo-career-center
---
# Notice
"""
    metadata = extract_source_metadata(Path("data/guide/notice.md"), text)

    assert metadata["source_authority"] == "official"
    assert metadata["effective_date"] == "2026-01-01"
    assert metadata["expires_at"] == "2027-12-31"


def test_unknown_authority_falls_back_to_reference() -> None:
    text = """---
source_authority: untrusted
---
# Notice
"""
    metadata = extract_source_metadata(Path("data/guide/notice.md"), text)
    assert metadata["source_authority"] == "reference"

