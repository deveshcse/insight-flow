"""Profile text / quality-report formatting helpers for CSV prep."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.connectors.quality.pipeline import format_quality_summary


def file_profile_as_quality_report(
    fp: dict[str, Any], work: pd.DataFrame
) -> dict[str, Any]:
    """Map structure verdict into the report shape agents already consume."""
    status = str(fp.get("analysis_status") or "ready")
    findings = list(fp.get("findings") or [])
    usable = list(fp.get("usable_row_ranges") or [])
    ignored = list(fp.get("ignored_row_ranges") or [])
    rows_before = int(fp.get("rows_before") or 0)
    rows_after = int(
        fp.get("rows_after") if fp.get("rows_after") is not None else len(work)
    )
    implicit: list[str] = []
    for r in ignored:
        implicit.append(
            f"excluded:file_profile_ignored:{{\"row_range\": [{r.get('start')}, {r.get('end')}]}}"
        )
    excluded = [
        {
            "kind": "file_profile_ignored",
            "rows": f"{r.get('start')}-{r.get('end')}",
            "reason": "Excluded by STEP 0 structure profile",
            "overridable": bool(fp.get("needs_user_confirm")),
        }
        for r in ignored
    ]
    summary = str(fp.get("data_handling") or f"File profile status={status}.")
    return {
        "issues_found": len(findings),
        "applied": [],
        "excluded_by_default": excluded,
        "normalizations": [],
        "signals": [],
        "issues": [
            {
                "kind": "file_profile",
                "location": {
                    "usable_row_ranges": usable,
                    "ignored_row_ranges": ignored,
                },
                "evidence": {"findings": findings, "analysis_status": status},
            }
        ],
        "applied_fixes": [],
        "deferred": [],
        "warnings": [str(f) for f in findings],
        "residual_signals": [],
        "rows_before": rows_before,
        "rows_after": rows_after,
        "summary": summary,
        "implicit_filters": implicit,
        "flagged_row_indices": [],
        "analysis_status": status,
        "data_handling": summary,
        "needs_user_confirm": bool(fp.get("needs_user_confirm")),
    }


def format_profile_text(
    df: pd.DataFrame,
    notes: list[str],
    warnings: list[str],
    columns: list[dict[str, Any]],
    quality_report: dict[str, Any] | None = None,
    file_profile: dict[str, Any] | None = None,
    user_context: str | None = None,
) -> str:
    fp = file_profile or {}
    status = (
        fp.get("analysis_status")
        or (quality_report or {}).get("analysis_status")
        or "ready"
    )
    lines = [
        f"SHAPE: {df.shape}",
        f"ANALYSIS_STATUS: {status}",
        f"DUPLICATE ROWS: {int(df.duplicated().sum()) if len(df) else 0}",
        "NOTES:",
    ]
    if notes:
        lines.extend(f"  {n}" for n in notes)
    else:
        lines.append("  (none)")
    context = str(user_context or "").strip()
    lines.append("")
    lines.append("USER CONTEXT:")
    if context:
        lines.extend(f"  {line}" for line in context.splitlines() if line.strip())
    else:
        lines.append("  (none)")
    lines.append("")
    lines.append("FILE PROFILE / DATA HANDLING:")
    lines.append(
        f"  {fp.get('data_handling') or format_quality_summary(quality_report)}"
    )
    if fp.get("usable_row_ranges") is not None:
        lines.append(f"  usable_row_ranges: {fp.get('usable_row_ranges')}")
    if fp.get("ignored_row_ranges") is not None:
        lines.append(f"  ignored_row_ranges: {fp.get('ignored_row_ranges')}")
    if quality_report:
        for filt in (quality_report.get("implicit_filters") or [])[:8]:
            lines.append(f"  implicit_filter: {filt}")
    lines.append("")
    for c in columns:
        line = (
            f"{c['name']} | {c['dtype']} | missing={c['missing']} "
            f"| unique={c['unique']} | role={c['role']}"
        )
        if c.get("description"):
            line += f" | desc={c['description']}"
        if c.get("values") is not None:
            line += f" | values={c['values']}"
        if "min" in c:
            line += f" | min={c['min']} max={c['max']}"
        lines.append(line)
    for w in warnings:
        lines.append(f"WARNING: {w}")
    lines.append("\nFIRST 5 ROWS:")
    lines.append(
        df.head().to_string() if len(df) else "(empty — blocked or no usable rows)"
    )
    return "\n".join(lines)


def infer_role(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if series.nunique(dropna=True) <= 25:
        return "category"
    return "text"


def detect_long_format(columns: list[dict[str, Any]]) -> dict[str, Any] | None:
    measure_names = {"metric", "variable", "indicator", "item", "measure", "type"}
    value_names = {"value", "amount", "val"}
    names = {c["name"].lower(): c["name"] for c in columns}
    measure_col = next((names[n] for n in measure_names if n in names), None)
    value_col = next((names[n] for n in value_names if n in names), None)
    if measure_col and value_col:
        return {"measure_col": measure_col, "value_col": value_col}
    return None


def jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # noqa: BLE001
            return str(value)
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:  # noqa: BLE001
            pass
    return str(value)


# Back-compat aliases used by column_profiler / older imports.
_format_profile_text = format_profile_text
_infer_role = infer_role
_detect_long_format = detect_long_format
_jsonable = jsonable
_file_profile_as_quality_report = file_profile_as_quality_report
