"""Deterministic analysis-scope estimates from STEP 0 profiles."""

from __future__ import annotations

from typing import Any

from app.agents.state import CsvQAState


def frame_metas(state: CsvQAState) -> list[dict[str, Any]]:
    frames = state.get("frames") or []
    if frames:
        return list(frames)
    profile = state.get("prep_profile") or state.get("profile") or {}
    return [
        {
            "document_id": state.get("document_id"),
            "filename": state.get("filename"),
            "alias": "df",
            "profile": state.get("profile") or profile,
            "prep_profile": profile,
        }
    ]


def estimate_analysis_scope(state: CsvQAState) -> dict[str, Any]:
    """Deterministic scope estimate from STEP 0 profiles (never invent rows)."""
    frames = frame_metas(state)
    files: list[dict[str, Any]] = []
    total_rows = 0
    for frame in frames:
        profile = frame.get("prep_profile") or frame.get("profile") or {}
        shape = profile.get("shape") or [
            profile.get("row_count"),
            profile.get("column_count"),
        ]
        rows = 0
        cols = 0
        if isinstance(shape, (list, tuple)) and shape:
            try:
                rows = int(shape[0] or 0)
            except (TypeError, ValueError):
                rows = 0
            if len(shape) > 1:
                try:
                    cols = int(shape[1] or 0)
                except (TypeError, ValueError):
                    cols = 0
        if not rows:
            try:
                rows = int(profile.get("row_count") or 0)
            except (TypeError, ValueError):
                rows = 0
        total_rows += max(rows, 0)
        files.append(
            {
                "filename": frame.get("filename"),
                "alias": frame.get("alias"),
                "estimated_rows": rows,
                "estimated_columns": cols,
            }
        )
    return {
        "estimated_rows": total_rows,
        "file_count": len(files),
        "files": files,
        "plan_steps": list(state.get("plan_steps") or []),
    }
