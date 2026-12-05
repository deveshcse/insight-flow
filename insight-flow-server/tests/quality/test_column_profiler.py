"""Column profiler ignore rules."""

from __future__ import annotations

import pandas as pd

from app.documents.column_profiler import scan_csv_columns


def test_scan_ignores_mostly_empty_columns() -> None:
    df = pd.DataFrame(
        {
            "DATE": [f"2021-06-{i:02d}" for i in range(1, 11)],
            "AMT": list(range(1, 11)),
            "NOTES": ["", "N/A", "-", "", "", None, "", "", "x", ""],
            "EMPTY": [""] * 10,
        }
    )
    columns, _profile = scan_csv_columns(df)
    by_name = {c["original_name"]: c for c in columns}
    assert by_name["DATE"]["is_ignored"] is False
    assert by_name["AMT"]["is_ignored"] is False
    assert by_name["EMPTY"]["is_ignored"] is True
    assert by_name["NOTES"]["is_ignored"] is True
    assert "mostly empty" in (by_name["NOTES"]["ignore_reason"] or "").lower()
