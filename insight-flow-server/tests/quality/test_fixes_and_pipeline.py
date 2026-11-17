"""Fix executor + pipeline policy / property tests."""

from __future__ import annotations

import pandas as pd
import pytest

from app.connectors.csv_prep import prepare_dataframe
from app.connectors.quality.detectors import detect_all
from app.connectors.quality.fixes import FixValidationError, apply_fix, validate_fix_params
from app.connectors.quality.pipeline import run_quality_pipeline
from app.connectors.quality.types import QualityIssue


def test_validate_requires_params() -> None:
    with pytest.raises(FixValidationError):
        validate_fix_params("drop_rows", {})
    with pytest.raises(FixValidationError):
        validate_fix_params("coerce_numeric", {})
    with pytest.raises(FixValidationError):
        validate_fix_params("nope", {})  # type: ignore[arg-type]


def test_coerce_and_normalize(
    numeric_as_text_df: pd.DataFrame, category_variants_df: pd.DataFrame
) -> None:
    issue: QualityIssue = {
        "kind": "numeric_as_text",
        "proposed_fix": {"op": "coerce_numeric", "params": {"columns": ["price"]}},
        "confidence": 0.95,
        "risk": "safe",
        "evidence": {"reason": "numeric_as_text"},
    }
    out, log, _ = apply_fix(numeric_as_text_df, issue, auto_applied=True)
    assert pd.api.types.is_numeric_dtype(out["price"])
    assert log["rows_before"] == log["rows_after"]

    issue2: QualityIssue = {
        "kind": "categorical_variants",
        "proposed_fix": {
            "op": "normalize_categories",
            "params": {"columns": ["region"]},
        },
        "confidence": 0.9,
        "risk": "safe",
        "evidence": {"reason": "categorical_variants"},
    }
    out2, _, _ = apply_fix(category_variants_df, issue2, auto_applied=True)
    norms = {str(v).strip().lower() for v in out2["region"].dropna()}
    # Variants collapsed toward a single canonical spelling per key.
    assert len(out2["region"].dropna().unique()) < len(
        category_variants_df["region"].dropna().unique()
    )
    assert "north" in norms or "south" in norms


def test_drop_rows_records_reason(repeated_header_df: pd.DataFrame) -> None:
    issue: QualityIssue = {
        "kind": "repeated_header_rows",
        "proposed_fix": {"op": "drop_rows", "params": {"row_indices": [1]}},
        "confidence": 0.95,
        "risk": "safe",
        "evidence": {"reason": "repeated_header_rows"},
    }
    out, log, _ = apply_fix(repeated_header_df, issue, auto_applied=True)
    assert log["rows_after"] == log["rows_before"] - 1
    assert log["reason"]
    assert len(out) == len(repeated_header_df) - 1


def test_pipeline_clean_is_noop(clean_df: pd.DataFrame) -> None:
    out, report = run_quality_pipeline(clean_df, use_llm=False)
    assert len(out) == len(clean_df)
    assert report["rows_before"] == report["rows_after"]
    assert report["applied_fixes"] == []


def test_pipeline_idempotent(numeric_as_text_df: pd.DataFrame) -> None:
    once, report1 = run_quality_pipeline(numeric_as_text_df, use_llm=False)
    twice, report2 = run_quality_pipeline(once, use_llm=False)
    assert len(once) == len(twice)
    # Second pass should not keep applying structural changes.
    assert report2["rows_before"] == report2["rows_after"]
    # Coerce may still be proposed if residual numeric_as_text is gone.
    assert pd.api.types.is_numeric_dtype(twice["price"])
    _ = report1


def test_prepare_dataframe_embeds_quality_report(clean_df: pd.DataFrame) -> None:
    _df, profile = prepare_dataframe(
        clean_df, run_quality=True, quality_use_llm=False
    )
    assert "data_quality_report" in profile
    assert "FILE PROFILE / DATA HANDLING:" in profile["profile_text"]
    assert profile["data_quality_report"]["summary"]


def test_combination_stacked_and_numeric(stacked_tables_df: pd.DataFrame) -> None:
    kinds = {s["kind"] for s in detect_all(stacked_tables_df)}
    assert kinds  # at least one signal on messy stacked input
