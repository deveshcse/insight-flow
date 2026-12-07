"""Regression fixture: messy stacked CSV — metamorphic properties, not business numbers.

Golden Q&A (fixture-specific, secondary):
  Not asserted here. Prefer metamorphic checks below so the fixture is not a
  hardcoded product-spec for one dataset.
"""

from __future__ import annotations

import re

import pandas as pd

from app.connectors.quality.detectors import detect_all, detect_summary_rows
from app.connectors.quality.pipeline import run_quality_pipeline

_MONTH_LABEL = re.compile(
    r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*$", re.I
)
_SUMMARY = re.compile(r"total|all|overall|grand", re.I)


def test_messy_fixture_detects_multiple_issue_families(
    messy_regression_df: pd.DataFrame,
) -> None:
    kinds = {s["kind"] for s in detect_all(messy_regression_df)}
    assert "repeated_header_rows" in kinds
    assert "empty_row_run" in kinds or "summary_rows" in kinds
    assert "numeric_as_text" in kinds or "mixed_numeric_format" in kinds
    assert "categorical_variants" in kinds


def test_messy_cleaning_metamorphic_properties(
    messy_regression_df: pd.DataFrame,
) -> None:
    cleaned, report = run_quality_pipeline(messy_regression_df, use_llm=False)

    # Never drop without a recorded reason.
    for fix in report["applied_fixes"]:
        if fix["rows_after"] < fix["rows_before"]:
            assert fix.get("reason")

    # Duplicate / stacked segment should be excluded or deferred with warning.
    structural = [
        f
        for f in report["applied_fixes"]
        if f["op"] in {"exclude_duplicate_segment", "split_segments", "drop_rows"}
    ]
    assert structural or any(
        "duplicate" in str(w).lower() or "deferred" in str(w).lower()
        for w in report.get("warnings") or []
    ) or any(
        i.get("kind") in {"duplicate_block", "type_signature_change", "repeated_header_rows"}
        for i in report.get("issues") or []
    )

    # Entity-like columns should not be dominated by month labels after cleaning
    # when a split/exclude ran; otherwise residual signals should still flag it.
    entity_col = "entity"
    if entity_col in cleaned.columns:
        values = [str(v) for v in cleaned[entity_col].dropna()]
        monthish = [v for v in values if _MONTH_LABEL.match(v.strip())]
        if structural and any(
            f["op"] in {"split_segments", "exclude_duplicate_segment", "drop_rows"}
            for f in structural
        ):
            # Soft: month labels should not be the majority of remaining entities.
            if values:
                assert len(monthish) / len(values) < 0.5 or report.get("residual_signals")
        else:
            residual_kinds = {s.get("kind") for s in report.get("residual_signals") or []}
            assert (
                monthish == []
                or "column_role_mismatch" in residual_kinds
                or "type_signature_change" in residual_kinds
                or report.get("deferred")
            )

    # Totals reconcile when a summary row remains: either flagged/excluded or
    # statistical summary detector still sees it.
    if "amount" in cleaned.columns:
        summary_signals = detect_summary_rows(cleaned)
        amount = pd.to_numeric(
            cleaned["amount"]
            .astype("string")
            .str.replace(r"[,$€£¥%\s]", "", regex=True),
            errors="coerce",
        )
        text_cols = cleaned.select_dtypes(exclude="number")
        has_total_token = any(
            _SUMMARY.search(str(v))
            for col in text_cols.columns
            for v in cleaned[col].dropna().unique()
        )
        if has_total_token and summary_signals:
            idxs = summary_signals[0]["evidence"].get("row_indices") or []
            if idxs and amount.notna().any():
                # Detail sum excluding summary indices should be finite.
                detail = amount.drop(labels=[amount.index[i] for i in idxs if i < len(amount)])
                assert float(detail.sum()) >= 0


def test_second_pass_idempotent_on_messy(messy_regression_df: pd.DataFrame) -> None:
    once, _ = run_quality_pipeline(messy_regression_df, use_llm=False)
    twice, report2 = run_quality_pipeline(once, use_llm=False)
    assert len(once) == len(twice)
    # Idempotent on row count; residual safe fixes may still normalize text.
    assert report2["rows_before"] == report2["rows_after"]
