"""STEP 0 CSV prep/profile: structure verdict, then light deterministic prep."""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.connectors.csv_prep_columns import (
    DATE_HINT,
    TOTAL_HINT,
    apply_column_config,
    build_prep_profile,
    coerce_and_fill,
)
from app.connectors.csv_prep_format import (
    detect_long_format,
    format_profile_text,
    infer_role,
    jsonable,
)
from app.connectors.llm_file_profile import (
    is_stale_full_file_llm_failure,
    load_csv_as_text_table,
    slice_rows_by_ranges,
    text_table_to_dataframe,
)
from app.connectors.structure_profile import profile_file_structure
from app.core.config import get_settings

# Re-exports for column_profiler and tests.
_detect_long_format = detect_long_format
_format_profile_text = format_profile_text
_infer_role = infer_role
_jsonable = jsonable


def prepare_csv_bytes(
    csv_bytes: bytes,
    *,
    filename: str = "upload.csv",
    column_config: list[dict[str, Any]] | None = None,
    file_profile_use_llm: bool | None = None,
    cached_file_profile: dict[str, Any] | None = None,
    user_context: str | None = None,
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
            user_context=user_context,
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
    return prepare_dataframe(
        work,
        column_config=column_config,
        run_quality=run_quality,
        quality_use_llm=settings.quality_use_llm if run_quality else False,
        file_profile=verdict,
        user_context=user_context,
    )


def prepare_dataframe(
    df: pd.DataFrame,
    *,
    column_config: list[dict[str, Any]] | None = None,
    run_quality: bool | None = None,
    quality_use_llm: bool | None = None,
    file_profile: dict[str, Any] | None = None,
    user_context: str | None = None,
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
    context = str(user_context or fp.get("user_context") or "").strip()

    work.columns = [str(c).strip() for c in work.columns]

    if column_config:
        work, notes, descriptions = apply_column_config(work, column_config, notes)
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

    if status != "blocked" and len(work):
        work, notes, warnings, quality_report = coerce_and_fill(
            work,
            notes,
            warnings,
            column_config=column_config,
            do_quality=do_quality,
            quality_use_llm=quality_use_llm,
            settings=settings,
        )

    return work, build_prep_profile(
        work,
        notes=notes,
        warnings=warnings,
        descriptions=descriptions,
        quality_report=quality_report,
        fp=fp,
        status=status,
        context=context,
    )
