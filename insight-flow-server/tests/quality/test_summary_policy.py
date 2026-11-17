"""Summary-row policy: keep real entities; flag confirmed totals."""

from __future__ import annotations

import pandas as pd

from app.connectors.quality.detectors import detect_summary_rows
from app.connectors.quality.pipeline import run_quality_pipeline


def test_ambiguous_total_name_is_kept(ambiguous_total_name_df: pd.DataFrame) -> None:
    signals = detect_summary_rows(ambiguous_total_name_df)
    assert signals == []

    cleaned, report = run_quality_pipeline(ambiguous_total_name_df, use_llm=False)
    assert len(cleaned) == len(ambiguous_total_name_df)
    assert "Total Solutions Ltd" in set(cleaned["customer"].astype(str))
    assert report["issues_found"] == 0 or all(
        i.get("kind") != "summary_row" for i in report.get("issues") or []
    )


def test_confirmed_total_is_flagged(confirmed_total_df: pd.DataFrame) -> None:
    signals = detect_summary_rows(confirmed_total_df)
    assert signals
    assert 3 in (signals[0]["evidence"].get("statistical_hits") or [])

    cleaned, report = run_quality_pipeline(confirmed_total_df, use_llm=False)
    # Row kept in the frame but flagged / listed — never silently deleted without reason.
    assert len(cleaned) == len(confirmed_total_df) or any(
        f.get("reason") for f in report.get("applied_fixes") or []
    )
    kinds = {i.get("kind") for i in report.get("issues") or []}
    assert "summary_row" in kinds or report.get("flagged_row_indices")


def test_clean_report_shape(clean_df: pd.DataFrame) -> None:
    _out, report = run_quality_pipeline(clean_df, use_llm=False)
    assert report["issues_found"] == 0
    assert report["applied"] == []
    assert report["excluded_by_default"] == []
    assert report["normalizations"] == []
    assert report["residual_signals"] == []
    assert "no data-quality issues found" in report["summary"].lower()


def test_category_normalization_public_shape(category_variants_df: pd.DataFrame) -> None:
    _out, report = run_quality_pipeline(category_variants_df, use_llm=False)
    assert isinstance(report.get("normalizations"), list)
    if report["normalizations"]:
        assert "column" in report["normalizations"][0]
        assert "merged" in report["normalizations"][0]
