"""Extract source metadata used by the career-domain evidence policy."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ALLOWED_AUTHORITIES = {"official", "department", "reference", "community"}


def extract_source_metadata(path: Path, text: str) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "source_authority": infer_source_authority(path),
        "source_filename": path.name,
    }
    if text.startswith("---\n"):
        closing = text.find("\n---", 4)
        if closing != -1:
            raw = yaml.safe_load(text[4:closing]) or {}
            if isinstance(raw, dict):
                for key in (
                    "source_authority",
                    "effective_date",
                    "expires_at",
                    "department",
                    "document_type",
                    "source_url",
                ):
                    if key in raw and raw[key] is not None:
                        metadata[key] = str(raw[key])
    authority = str(metadata.get("source_authority", "reference")).lower()
    metadata["source_authority"] = (
        authority if authority in ALLOWED_AUTHORITIES else "reference"
    )
    return metadata


def infer_source_authority(path: Path) -> str:
    parts = {part.lower() for part in path.parts}
    if parts & {"official", "学校官方", "school_official"}:
        return "official"
    if parts & {"department", "学院", "college"}:
        return "department"
    if parts & {"community", "学生分享"}:
        return "community"
    return "reference"

