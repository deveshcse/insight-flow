"""Column config apply + type coerce / empty-fill for CSV prep."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from app.connectors.csv_prep_format import (
    detect_long_format,
    file_profile_as_quality_report,
    format_profile_text,
    infer_role,
    jsonable,
)
from app.connectors.empty_fill import apply_empty_fills
from app.connectors.quality.pipeline import format_quality_summary, run_quality_pipeline

DATE_HINT = re.compile(r"date|time|day|month|period", re.I)
TOTAL_HINT = re.compile(
    r"^\s*(grand\s+)?(sub)?totals?\s*$|^\s*all\s*$|^\s*overall\s*$|"
    r"^\s*sum\s*$|^\s*average\s*$|^\s*mean\s*$",
    re.I,
)


def apply_column_config(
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

    remaining = [c for c in keep_originals if c in work.columns]
    if remaining:
        work = work[remaining]

    if rename_map:
        work = work.rename(columns=rename_map)
        notes.append(f"Renamed columns: {rename_map}")

    return work, notes, descriptions


def coerce_and_fill(
    work: pd.DataFrame,
    notes: list[str],
    warnings: list[str],
    *,
    column_config: list[dict[str, Any]] | None,
    do_quality: bool,
    quality_use_llm: bool | None,
    settings: Any,
) -> tuple[pd.DataFrame, list[str], list[str], dict[str, Any] | None]:
    quality_report: dict[str, Any] | None = None
    if do_quality:
        use_llm = (
            settings.quality_use_llm
            if quality_use_llm is None
            else bool(quality_use_llm)
        )
        work, quality_report = run_quality_pipeline(work, use_llm=use_llm)
        notes.append(f"Legacy data quality: {format_quality_summary(quality_report)}")
        for w in quality_report.get("warnings") or []:
            warnings.append(str(w))

    for c in list(work.select_dtypes(exclude="number").columns):
        cleaned = work[c].astype("string").str.replace(r"[,$%\s]", "", regex=True)
        num = pd.to_numeric(cleaned, errors="coerce")
        denom = max(int(work[c].notna().sum()), 1)
        if float(num.notna().sum()) / denom < 0.8:
            continue
        bad = work.loc[num.isna() & work[c].notna(), c]
        if len(bad):
            notes.append(
                f"Column '{c}': {len(bad)} non-numeric cells turned into NaN. "
                f"Values were: {bad.unique()[:10].tolist()}"
            )
        work[c] = num

    for c in list(work.select_dtypes(exclude="number").columns):
        sample = work[c].dropna().astype("string").head(40)
        if sample.empty:
            continue
        tentative = pd.to_datetime(sample, errors="coerce", format="mixed")
        sample_rate = float(tentative.notna().mean())
        name_boost = 0.15 if DATE_HINT.search(str(c)) else 0.0
        if sample_rate + name_boost <= 0.8 or sample_rate < 0.7:
            continue
        parsed = pd.to_datetime(work[c], errors="coerce", format="mixed")
        if float(parsed.notna().mean()) >= 0.7:
            work[c] = parsed
            notes.append(f"Column '{c}' converted to dates.")

    if column_config:
        work, notes = apply_empty_fills(work, column_config, notes)
    return work, notes, warnings, quality_report


def build_prep_profile(
    work: pd.DataFrame,
    *,
    notes: list[str],
    warnings: list[str],
    descriptions: dict[str, str],
    quality_report: dict[str, Any] | None,
    fp: dict[str, Any],
    status: str,
    context: str,
) -> dict[str, Any]:
    columns_profile: list[dict[str, Any]] = []
    for c in work.columns:
        s = work[c]
        entry: dict[str, Any] = {
            "name": str(c),
            "dtype": str(s.dtype),
            "missing": int(s.isna().sum()),
            "unique": int(s.nunique(dropna=True)),
            "role": infer_role(s),
        }
        desc = descriptions.get(str(c))
        if desc:
            entry["description"] = desc
        if s.dtype == "object" or str(s.dtype).startswith("string") or entry["unique"] <= 25:
            entry["values"] = [jsonable(v) for v in s.dropna().unique()[:25]]
        if pd.api.types.is_numeric_dtype(s) and s.notna().any():
            entry["min"] = jsonable(s.min())
            entry["max"] = jsonable(s.max())
        columns_profile.append(entry)
        if not pd.api.types.is_numeric_dtype(s):
            hits = [str(v) for v in s.dropna().unique() if TOTAL_HINT.search(str(v))]
            if hits:
                warnings.append(
                    f"Column '{c}' has possible total/summary values: {hits[:10]}"
                )

    dq = quality_report or file_profile_as_quality_report(fp, work)
    sample = (
        [
            {str(k): jsonable(v) for k, v in row.items()}
            for row in work.head(5)
            .astype(object)
            .where(pd.notnull(work.head(5)), None)
            .to_dict(orient="records")
        ]
        if len(work)
        else []
    )
    return {
        "shape": [int(work.shape[0]), int(work.shape[1])],
        "row_count": int(work.shape[0]),
        "column_count": int(work.shape[1]),
        "duplicate_row_count": int(work.duplicated().sum()) if len(work) else 0,
        "notes": notes,
        "warnings": warnings,
        "long_format": detect_long_format(columns_profile),
        "columns": columns_profile,
        "sample_rows": sample,
        "analysis_status": status,
        "data_handling": str(fp.get("data_handling") or ""),
        "needs_user_confirm": bool(fp.get("needs_user_confirm")),
        "assumptions": list(fp.get("assumptions") or []),
        "usable_row_ranges": list(fp.get("usable_row_ranges") or []),
        "ignored_row_ranges": list(fp.get("ignored_row_ranges") or []),
        "file_profile_findings": list(fp.get("findings") or []),
        "data_quality_report": dq,
        "user_context": context or None,
        "profile_text": format_profile_text(
            work, notes, warnings, columns_profile, dq,
            file_profile=fp, user_context=context or None,
        ),
    }
