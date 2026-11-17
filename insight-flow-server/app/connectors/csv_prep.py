"""Deterministic STEP 0 CSV prep/profile (Data Analyst agent)."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from app.connectors.quality.pipeline import format_quality_summary, run_quality_pipeline
from app.core.config import get_settings

# Whole-cell only — do not flag entity names like "Total Solutions Ltd".
TOTAL_HINT = re.compile(
    r"^\s*(grand\s+)?(sub)?totals?\s*$|^\s*all\s*$|^\s*overall\s*$|"
    r"^\s*sum\s*$|^\s*average\s*$|^\s*mean\s*$",
    re.I,
)
DATE_HINT = re.compile(r"date|time|day|month|period", re.I)


def prepare_dataframe(
    df: pd.DataFrame,
    *,
    column_config: list[dict[str, Any]] | None = None,
    run_quality: bool = True,
    quality_use_llm: bool | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean common CSV problems and build an analyst profile.

    When ``column_config`` is provided (saved document columns), ignored columns
    are dropped and display names are applied before cleaning.
    Without config, legacy behavior drops Unnamed / all-null columns.

    STEP 0 also runs the general data-quality pipeline (detect → diagnose → act)
    unless ``run_quality`` is False. Results land in ``data_quality_report``.
    """
    work = df.copy()
    notes: list[str] = []
    warnings: list[str] = []
    descriptions: dict[str, str] = {}
    quality_report: dict[str, Any] | None = None

    work.columns = [str(c).strip() for c in work.columns]

    if column_config:
        work, notes, descriptions = _apply_column_config(work, column_config, notes)
    else:
        unnamed = [c for c in work.columns if str(c).startswith("Unnamed")]
        if unnamed:
            work = work.drop(columns=unnamed)
            notes.append(f"Dropped junk columns: {unnamed}")
        before = list(work.columns)
        work = work.dropna(axis=1, how="all")
        dropped_empty = [c for c in before if c not in work.columns]
        if dropped_empty:
            notes.append(f"Dropped empty columns: {dropped_empty}")

    for c in list(work.select_dtypes(exclude="number").columns):
        work[c] = work[c].astype("string").str.strip()

    if run_quality:
        settings = get_settings()
        use_llm = (
            settings.quality_use_llm
            if quality_use_llm is None
            else bool(quality_use_llm)
        )
        work, quality_report = run_quality_pipeline(work, use_llm=use_llm)
        q_summary = format_quality_summary(quality_report)
        notes.append(f"Data quality: {q_summary}")
        for w in quality_report.get("warnings") or []:
            warnings.append(str(w))

    for c in list(work.select_dtypes(exclude="number").columns):
        cleaned = work[c].astype("string").str.replace(r"[,$%\s]", "", regex=True)
        num = pd.to_numeric(cleaned, errors="coerce")
        denom = max(int(work[c].notna().sum()), 1)
        ok = float(num.notna().sum()) / denom
        if ok >= 0.8:
            bad = work.loc[num.isna() & work[c].notna(), c]
            if len(bad):
                notes.append(
                    f"Column '{c}': {len(bad)} non-numeric cells turned into NaN. "
                    f"Values were: {bad.unique()[:10].tolist()}"
                )
            work[c] = num

    for c in list(work.select_dtypes(exclude="number").columns):
        # Date coercion is evidence-driven. DATE_HINT only boosts; never required.
        sample = work[c].dropna().astype("string").head(40)
        if sample.empty:
            continue
        tentative = pd.to_datetime(sample, errors="coerce", format="mixed")
        sample_rate = float(tentative.notna().mean())
        name_boost = 0.15 if DATE_HINT.search(str(c)) else 0.0
        if sample_rate + name_boost <= 0.8 or sample_rate < 0.7:
            continue
        parsed = pd.to_datetime(work[c], errors="coerce", format="mixed")
        parse_rate = float(parsed.notna().mean()) if len(work) else 0.0
        if parse_rate >= 0.7:
            work[c] = parsed
            notes.append(f"Column '{c}' converted to dates.")

    columns_profile: list[dict[str, Any]] = []
    for c in work.columns:
        s = work[c]
        entry: dict[str, Any] = {
            "name": str(c),
            "dtype": str(s.dtype),
            "missing": int(s.isna().sum()),
            "unique": int(s.nunique(dropna=True)),
            "role": _infer_role(s),
        }
        desc = descriptions.get(str(c))
        if desc:
            entry["description"] = desc
        if (
            s.dtype == "object"
            or str(s.dtype).startswith("string")
            or entry["unique"] <= 25
        ):
            vals = s.dropna().unique()
            entry["values"] = [_jsonable(v) for v in vals[:25]]
        if pd.api.types.is_numeric_dtype(s) and s.notna().any():
            entry["min"] = _jsonable(s.min())
            entry["max"] = _jsonable(s.max())
        columns_profile.append(entry)

        if not pd.api.types.is_numeric_dtype(s):
            hits = [
                str(v)
                for v in s.dropna().unique()
                if TOTAL_HINT.search(str(v))
            ]
            if hits:
                warnings.append(
                    f"Column '{c}' has possible total/summary values: {hits[:10]}"
                )

    long_format = _detect_long_format(columns_profile)

    profile: dict[str, Any] = {
        "shape": [int(work.shape[0]), int(work.shape[1])],
        "row_count": int(work.shape[0]),
        "column_count": int(work.shape[1]),
        "duplicate_row_count": int(work.duplicated().sum()),
        "notes": notes,
        "warnings": warnings,
        "long_format": long_format,
        "columns": columns_profile,
        "sample_rows": [
            {str(k): _jsonable(v) for k, v in row.items()}
            for row in work.head(5)
            .astype(object)
            .where(pd.notnull(work.head(5)), None)
            .to_dict(orient="records")
        ],
        "data_quality_report": quality_report
        or {
            "issues_found": 0,
            "applied": [],
            "excluded_by_default": [],
            "normalizations": [],
            "signals": [],
            "issues": [],
            "applied_fixes": [],
            "deferred": [],
            "warnings": [],
            "residual_signals": [],
            "rows_before": int(work.shape[0]),
            "rows_after": int(work.shape[0]),
            "summary": "Quality pipeline skipped.",
            "implicit_filters": [],
            "flagged_row_indices": [],
        },
        "profile_text": _format_profile_text(
            work, notes, warnings, columns_profile, quality_report
        ),
    }
    return work, profile


def _apply_column_config(
    work: pd.DataFrame,
    column_config: list[dict[str, Any]],
    notes: list[str],
) -> tuple[pd.DataFrame, list[str], dict[str, str]]:
    """Drop ignored columns and rename to display names."""
    descriptions: dict[str, str] = {}
    rename_map: dict[str, str] = {}
    keep_originals: list[str] = []
    ignored_names: list[str] = []

    original_set = {str(c) for c in work.columns}
    for item in sorted(column_config, key=lambda x: int(x.get("position", 0))):
        original = str(item.get("original_name") or "").strip()
        if not original or original not in original_set:
            continue
        if bool(item.get("is_ignored")):
            ignored_names.append(original)
            continue
        display = str(item.get("display_name") or original).strip() or original
        keep_originals.append(original)
        if display != original:
            rename_map[original] = display
        desc = item.get("description")
        if isinstance(desc, str) and desc.strip():
            descriptions[display] = desc.strip()

    if ignored_names:
        work = work.drop(columns=[c for c in ignored_names if c in work.columns])
        notes.append(f"Ignored columns per user config: {ignored_names}")

    # Keep only configured active columns (preserve CSV order via keep_originals).
    remaining = [c for c in keep_originals if c in work.columns]
    if remaining:
        work = work[remaining]

    if rename_map:
        work = work.rename(columns=rename_map)
        notes.append(f"Renamed columns: {rename_map}")

    return work, notes, descriptions


def _infer_role(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if series.nunique(dropna=True) <= 25:
        return "category"
    return "text"


def _detect_long_format(columns: list[dict[str, Any]]) -> dict[str, Any] | None:
    measure_names = {"metric", "variable", "indicator", "item", "measure", "type"}
    value_names = {"value", "amount", "val"}
    names = {c["name"].lower(): c["name"] for c in columns}
    measure_col = next((names[n] for n in measure_names if n in names), None)
    value_col = next((names[n] for n in value_names if n in names), None)
    if measure_col and value_col:
        return {"measure_col": measure_col, "value_col": value_col}
    return None


def _format_profile_text(
    df: pd.DataFrame,
    notes: list[str],
    warnings: list[str],
    columns: list[dict[str, Any]],
    quality_report: dict[str, Any] | None = None,
) -> str:
    lines = [
        f"SHAPE: {df.shape}",
        f"DUPLICATE ROWS: {int(df.duplicated().sum())}",
        "NOTES:",
    ]
    if notes:
        lines.extend(f"  {n}" for n in notes)
    else:
        lines.append("  (none)")
    lines.append("")
    lines.append("DATA QUALITY:")
    lines.append(f"  {format_quality_summary(quality_report)}")
    if quality_report:
        for fix in (quality_report.get("applied_fixes") or [])[:8]:
            lines.append(
                f"  fix: {fix.get('op')} reason={fix.get('reason')} "
                f"rows {fix.get('rows_before')}→{fix.get('rows_after')}"
            )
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
    lines.append(df.head().to_string())
    return "\n".join(lines)


def _jsonable(value: Any) -> Any:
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
