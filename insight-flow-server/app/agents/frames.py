"""Helpers for multi-CSV frame aliases and citation metadata."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class CsvFrameInput:
    document_id: UUID
    filename: str
    csv_bytes: bytes
    profile: dict[str, Any] | None
    column_config: list[dict[str, Any]] | None = None


def _stem_alias(filename: str) -> str:
    stem = Path(filename or "file").stem
    safe = re.sub(r"[^0-9a-zA-Z_]+", "_", stem).strip("_").lower()
    if not safe:
        safe = "file"
    if safe[0].isdigit():
        safe = f"f_{safe}"
    return f"df_{safe}"


def assign_aliases(filenames: list[str]) -> list[str]:
    """Stable unique aliases. Single file always uses `df` for back-compat."""
    if len(filenames) == 1:
        return ["df"]
    used: set[str] = set()
    aliases: list[str] = []
    for index, name in enumerate(filenames):
        base = _stem_alias(name)
        alias = base
        n = 2
        while alias in used:
            alias = f"{base}_{n}"
            n += 1
        used.add(alias)
        aliases.append(alias)
    return aliases


def frames_catalog(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """JSON-friendly catalog for planner/explorer prompts."""
    catalog: list[dict[str, Any]] = []
    for frame in frames:
        profile = frame.get("prep_profile") or frame.get("profile") or {}
        dq = profile.get("data_quality_report") or {}
        catalog.append(
            {
                "document_id": frame.get("document_id"),
                "filename": frame.get("filename"),
                "alias": frame.get("alias"),
                "shape": profile.get("shape"),
                "analysis_status": profile.get("analysis_status")
                or dq.get("analysis_status"),
                "data_handling": profile.get("data_handling")
                or dq.get("data_handling")
                or "",
                "usable_row_ranges": profile.get("usable_row_ranges") or [],
                "ignored_row_ranges": profile.get("ignored_row_ranges") or [],
                "needs_user_confirm": bool(
                    profile.get("needs_user_confirm")
                    or dq.get("needs_user_confirm")
                ),
                "warnings": profile.get("warnings") or [],
                "notes": profile.get("notes") or [],
                "user_context": profile.get("user_context") or "",
                "long_format": profile.get("long_format"),
                "columns": profile.get("columns") or [],
                "sample_rows": (profile.get("sample_rows") or [])[:3],
                "profile_text": profile.get("profile_text"),
                "data_quality_report": {
                    "summary": dq.get("summary"),
                    "issues_found": dq.get("issues_found", 0),
                    "applied": dq.get("applied") or [],
                    "excluded_by_default": dq.get("excluded_by_default") or [],
                    "normalizations": dq.get("normalizations") or [],
                    "warnings": dq.get("warnings") or [],
                    "applied_fixes": dq.get("applied_fixes") or [],
                    "deferred": dq.get("deferred") or [],
                    "implicit_filters": dq.get("implicit_filters") or [],
                    "rows_before": dq.get("rows_before"),
                    "rows_after": dq.get("rows_after"),
                    "analysis_status": dq.get("analysis_status")
                    or profile.get("analysis_status"),
                    "data_handling": dq.get("data_handling")
                    or profile.get("data_handling"),
                    "residual_signals": (dq.get("residual_signals") or [])[:8],
                    "residual_signal_kinds": [
                        s.get("kind")
                        for s in (dq.get("residual_signals") or [])
                        if s.get("kind")
                    ][:12],
                },
            }
        )
    return catalog


def resolve_used_documents(
    *,
    frames: list[dict[str, Any]],
    explorer_code: str | None,
    filters_used: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Infer which attached files/columns the explorer likely used."""
    code = explorer_code or ""
    filters = [str(f).strip() for f in (filters_used or []) if str(f).strip()]
    used: list[dict[str, Any]] = []

    if len(frames) == 1:
        frame = frames[0]
        columns = _columns_from_frame(frame, filters, code)
        used.append(
            {
                "document_id": frame.get("document_id"),
                "filename": frame.get("filename"),
                "alias": frame.get("alias") or "df",
                "columns": columns,
            }
        )
        return used

    for frame in frames:
        alias = str(frame.get("alias") or "")
        if not alias:
            continue
        # Match alias as a pandas identifier (df_orders, df_orders[...], etc.)
        if not re.search(rf"\b{re.escape(alias)}\b", code):
            continue
        used.append(
            {
                "document_id": frame.get("document_id"),
                "filename": frame.get("filename"),
                "alias": alias,
                "columns": _columns_from_frame(frame, filters, code),
            }
        )

    if not used and frames:
        # Fallback: cite all frames when we cannot tell
        for frame in frames:
            used.append(
                {
                    "document_id": frame.get("document_id"),
                    "filename": frame.get("filename"),
                    "alias": frame.get("alias"),
                    "columns": _columns_from_frame(frame, filters, code),
                }
            )
    return used


def _columns_from_frame(
    frame: dict[str, Any], filters: list[str], code: str
) -> list[str]:
    profile = frame.get("prep_profile") or frame.get("profile") or {}
    names = [
        str(c.get("name") or c.get("display_name") or "")
        for c in (profile.get("columns") or [])
        if (c.get("name") or c.get("display_name"))
    ]
    hit: list[str] = []
    for name in names:
        if name in filters or (name and name in code):
            hit.append(name)
    if hit:
        # Preserve order, unique
        seen: set[str] = set()
        ordered: list[str] = []
        for item in hit:
            if item in seen:
                continue
            seen.add(item)
            ordered.append(item)
        return ordered
    return names[:12]
