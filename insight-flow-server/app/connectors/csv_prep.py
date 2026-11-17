"""STEP 0 CSV prep/profile: LLM full-file verdict, then light deterministic prep."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from app.connectors.llm_file_profile import (
    is_stale_full_file_llm_failure,
    load_csv_as_text_table,
    slice_rows_by_ranges,
    text_table_to_dataframe,
)
from app.connectors.structure_profile import profile_file_structure
from app.connectors.quality.pipeline import format_quality_summary, run_quality_pipeline
from app.core.config import get_settings

# Whole-cell only — do not flag entity names like "Total Solutions Ltd".
TOTAL_HINT = re.compile(
    r"^\s*(grand\s+)?(sub)?totals?\s*$|^\s*all\s*$|^\s*overall\s*$|"
    r"^\s*sum\s*$|^\s*average\s*$|^\s*mean\s*$",
    re.I,
)
DATE_HINT = re.compile(r"date|time|day|month|period", re.I)


def prepare_csv_bytes(
    csv_bytes: bytes,
    *,
    filename: str = "upload.csv",
    column_config: list[dict[str, Any]] | None = None,
    file_profile_use_llm: bool | None = None,
    cached_file_profile: dict[str, Any] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """STEP 0 entry: cached or detector/sample verdict → slice → light prep."""
    settings = get_settings()
    cache_ok = (
        isinstance(cached_file_profile, dict)
        and str(cached_file_profile.get("analysis_status") or "").strip()
        in {"ready", "partial", "blocked"}
        and not is_stale_full_file_llm_failure(cached_file_profile)
    )
    if cache_ok:
        verdict = dict(cached_file_profile)
        assumptions = list(verdict.get("assumptions") or [])
        if "reused cached STEP 0 file_profile" not in assumptions:
            assumptions.append("reused cached STEP 0 file_profile")
        verdict["assumptions"] = assumptions
    else:
        verdict = profile_file_structure(
            csv_bytes,
            filename=filename,
            use_llm=file_profile_use_llm,
        )
    header, data = load_csv_as_text_table(csv_bytes)
    status = str(verdict.get("analysis_status") or "blocked")
    usable = list(verdict.get("usable_row_ranges") or [])

    if status == "blocked" or not usable:
        work = text_table_to_dataframe(header, [])
    else:
        sliced = slice_rows_by_ranges(data, usable)
        work = text_table_to_dataframe(header, sliced)

    run_quality = bool(settings.run_legacy_quality_pipeline)
    work, profile = prepare_dataframe(
        work,
        column_config=column_config,
        run_quality=run_quality,
        quality_use_llm=settings.quality_use_llm if run_quality else False,
        file_profile=verdict,
    )
    return work, profile


def prepare_dataframe(
    df: pd.DataFrame,
    *,
    column_config: list[dict[str, Any]] | None = None,
    run_quality: bool | None = None,
    quality_use_llm: bool | None = None,
    file_profile: dict[str, Any] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Light prep + analyst profile. Structural gate lives in ``file_profile``."""
    settings = get_settings()
    do_quality = (
        bool(settings.run_legacy_quality_pipeline)
        if run_quality is None
        else bool(run_quality)
    )

    work = df.copy()
    notes: list[str] = []
    warnings: list[str] = []
    descriptions: dict[str, str] = {}
    quality_report: dict[str, Any] | None = None
    fp = dict(file_profile or {})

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

    status = str(fp.get("analysis_status") or ("ready" if len(work) else "blocked"))
    if fp.get("data_handling"):
        notes.append(str(fp["data_handling"]))
    for finding in fp.get("findings") or []:
        warnings.append(str(finding))
    if fp.get("needs_user_confirm"):
        warnings.append("File profile is ambiguous — user confirmation recommended.")

    # Do not coerce types when blocked — leave empty / raw for disclosure only.
    if status != "blocked" and len(work):
        if do_quality:
            use_llm = (
                settings.quality_use_llm
                if quality_use_llm is None
                else bool(quality_use_llm)
            )
            work, quality_report = run_quality_pipeline(work, use_llm=use_llm)
            q_summary = format_quality_summary(quality_report)
            notes.append(f"Legacy data quality: {q_summary}")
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
    dq = quality_report or _file_profile_as_quality_report(fp, work)

    profile: dict[str, Any] = {
        "shape": [int(work.shape[0]), int(work.shape[1])],
        "row_count": int(work.shape[0]),
        "column_count": int(work.shape[1]),
        "duplicate_row_count": int(work.duplicated().sum()) if len(work) else 0,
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
        ]
        if len(work)
        else [],
        "analysis_status": status,
        "data_handling": str(fp.get("data_handling") or ""),
        "needs_user_confirm": bool(fp.get("needs_user_confirm")),
        "assumptions": list(fp.get("assumptions") or []),
        "usable_row_ranges": list(fp.get("usable_row_ranges") or []),
        "ignored_row_ranges": list(fp.get("ignored_row_ranges") or []),
        "file_profile_findings": list(fp.get("findings") or []),
        "data_quality_report": dq,
        "profile_text": _format_profile_text(
            work,
            notes,
            warnings,
            columns_profile,
            dq,
            file_profile=fp,
        ),
    }
    return work, profile


def _file_profile_as_quality_report(
    fp: dict[str, Any], work: pd.DataFrame
) -> dict[str, Any]:
    """Map LLM file verdict into the report shape agents already consume."""
    status = str(fp.get("analysis_status") or "ready")
    findings = list(fp.get("findings") or [])
    usable = list(fp.get("usable_row_ranges") or [])
    ignored = list(fp.get("ignored_row_ranges") or [])
    rows_before = int(fp.get("rows_before") or 0)
    rows_after = int(fp.get("rows_after") if fp.get("rows_after") is not None else len(work))
    implicit: list[str] = []
    for r in ignored:
        implicit.append(
            f"excluded:file_profile_ignored:{{\"row_range\": [{r.get('start')}, {r.get('end')}]}}"
        )
    excluded = [
        {
            "kind": "file_profile_ignored",
            "rows": f"{r.get('start')}-{r.get('end')}",
            "reason": "Excluded by LLM full-file profile",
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
                "location": {"usable_row_ranges": usable, "ignored_row_ranges": ignored},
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
    file_profile: dict[str, Any] | None = None,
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
    lines.append("")
    lines.append("FILE PROFILE / DATA HANDLING:")
    lines.append(f"  {fp.get('data_handling') or format_quality_summary(quality_report)}")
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
    lines.append(df.head().to_string() if len(df) else "(empty — blocked or no usable rows)")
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
