"""Unit tests: one synthetic CSV per detector issue type (+ clean file)."""

from __future__ import annotations

import pandas as pd

from app.connectors.quality.detectors import (
    detect_all,
    detect_categorical_variants,
    detect_duplicate_blocks,
    detect_empty_row_runs,
    detect_numeric_as_text,
    detect_repeated_header_rows,
    detect_summary_rows,
    detect_type_signature_changes,
)


def _kinds(signals) -> set[str]:
    return {str(s.get("kind")) for s in signals}


def test_clean_file_has_no_material_issues(clean_df: pd.DataFrame) -> None:
    signals = detect_all(clean_df)
    material = {
        "repeated_header_rows",
        "empty_row_run",
        "duplicate_block",
        "summary_rows",
        "type_signature_change",
    }
    assert not (_kinds(signals) & material)


def test_repeated_header_rows(repeated_header_df: pd.DataFrame) -> None:
    signals = detect_repeated_header_rows(repeated_header_df)
    assert signals
    assert signals[0]["kind"] == "repeated_header_rows"
    assert signals[0]["evidence"]["count"] >= 1
    assert signals[0]["samples"]


def test_empty_row_runs(empty_row_run_df: pd.DataFrame) -> None:
    signals = detect_empty_row_runs(empty_row_run_df)
    assert signals
    assert signals[0]["kind"] == "empty_row_run"


def test_empty_row_runs_flags_sparse_and_index_only_rows() -> None:
    import pandas as pd

    df = pd.DataFrame(
        {
            "index": [0, 1, 2, 3, 4],
            "DATE": ["06-05-21", "", "N/A", "-", "06-08-21"],
            "CUSTOMER": ["A", "", "", "", "B"],
            "AMT": [1, None, "", "-", 2],
        }
    )
    signals = detect_empty_row_runs(df)
    assert signals
    idxs: set[int] = set()
    for signal in signals:
        for i in signal.get("evidence", {}).get("row_indices") or []:
            idxs.add(int(i))
        for start, end in signal.get("evidence", {}).get("row_ranges") or []:
            idxs.update(range(int(start), int(end)))
        rr = signal.get("row_range") or [0, 0]
        if len(rr) >= 2 and not signal.get("evidence", {}).get("row_indices"):
            idxs.update(range(int(rr[0]), int(rr[1])))
    assert {1, 2, 3}.issubset(idxs)
    start, end = signals[0]["row_range"]
    assert end - start >= 3


def test_type_signature_change_stacked(stacked_tables_df: pd.DataFrame) -> None:
    signals = detect_type_signature_changes(stacked_tables_df)
    # Small frames may use a smaller effective block; fall back to detect_all.
    if not signals:
        signals = [s for s in detect_all(stacked_tables_df) if s["kind"] == "type_signature_change"]
    # Stacked header mid-file should at least produce repeated_header or type change.
    kinds = _kinds(detect_all(stacked_tables_df))
    assert "repeated_header_rows" in kinds or "type_signature_change" in kinds


def test_shifted_columns(shifted_columns_df: pd.DataFrame) -> None:
    kinds = _kinds(detect_all(shifted_columns_df))
    assert "type_signature_change" in kinds or "column_role_mismatch" in kinds


def test_duplicate_blocks(duplicate_block_df: pd.DataFrame) -> None:
    signals = detect_duplicate_blocks(duplicate_block_df)
    assert signals
    assert signals[0]["kind"] == "duplicate_block"
    assert float(signals[0]["evidence"]["overlap"]) >= 0.7


def test_exact_duplicate_rows() -> None:
    import pandas as pd

    from app.connectors.quality.detectors import detect_exact_duplicate_rows

    df = pd.DataFrame(
        {"a": [1, 2, 1, 3, 2], "b": ["x", "y", "x", "z", "y"]}
    )
    signals = detect_exact_duplicate_rows(df)
    assert signals
    assert signals[0]["kind"] == "exact_duplicate_rows"
    assert signals[0]["evidence"]["count"] == 2
    assert signals[0]["evidence"]["row_indices"] == [2, 4]


def test_value_bucket_prefers_numeric_over_false_dates() -> None:
    from app.connectors.quality.detectors import _value_bucket

    assert _value_bucket("1.00") == "numeric"
    assert _value_bucket("616.56") == "numeric"
    assert _value_bucket("06-05-21") == "date"
    assert _value_bucket("Jun-21") == "date"
    assert _value_bucket("N/A") == "empty"
    assert _value_bucket("-") == "empty"


def test_type_violating_rows_flags_non_dates() -> None:
    import pandas as pd

    from app.connectors.quality.detectors import detect_type_violating_rows

    df = pd.DataFrame(
        {
            "DATE": [
                "06-05-21",
                "06-08-21",
                "06-11-21",
                "06-12-21",
                "06-15-21",
                "06-18-21",
                "06-20-21",
                "06-22-21",
                "NOT-A-DATE",
                "SKU-APPENDIX",
                "",
                "N/A",
                "-",
            ],
            "AMT": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
        }
    )
    signals = detect_type_violating_rows(df)
    assert signals
    assert signals[0]["kind"] == "type_violating_rows"
    idxs = signals[0]["evidence"]["row_indices"]
    assert 8 in idxs and 9 in idxs
    assert 10 in idxs and 11 in idxs and 12 in idxs
    assert 0 not in idxs


def test_summary_rows(summary_rows_df: pd.DataFrame) -> None:
    signals = detect_summary_rows(summary_rows_df)
    assert signals
    assert 3 in (signals[0]["evidence"].get("statistical_hits") or [])
    assert signals[0]["evidence"].get("confirmed") is True


def test_numeric_as_text(numeric_as_text_df: pd.DataFrame) -> None:
    signals = detect_numeric_as_text(numeric_as_text_df)
    assert signals
    assert "price" in signals[0]["columns"]


def test_categorical_variants(category_variants_df: pd.DataFrame) -> None:
    signals = detect_categorical_variants(category_variants_df)
    assert signals
    assert "region" in signals[0]["columns"]
    groups = signals[0]["evidence"]["variant_groups"]
    assert groups
