"""Table parsing for PDF computation tools (fixture strings only)."""

from __future__ import annotations

import pytest

from app.documents.pdf_rag.table_parse import parse_markdown_table, table_to_dataframe

TABLE = (
    "| Quarter | Revenue | Cost |\n"
    "| --- | ---: | ---: |\n"
    "| Q1 | 1,000 | 800 |\n"
    "| Q2 | (50) | 950 |\n"
)


def test_parse_markdown_table_returns_headers_and_rows() -> None:
    headers, rows = parse_markdown_table(TABLE)
    assert headers == ["Quarter", "Revenue", "Cost"]
    assert rows == [["Q1", "1,000", "800"], ["Q2", "(50)", "950"]]


def test_table_to_dataframe_converts_numeric_columns() -> None:
    frame = table_to_dataframe(TABLE)
    assert list(frame["Quarter"]) == ["Q1", "Q2"]
    assert list(frame["Revenue"]) == [1000.0, -50.0]
    assert list(frame["Cost"]) == [800.0, 950.0]


def test_duplicate_and_blank_headers_are_made_unique() -> None:
    table = "| Value | Value |  |\n| --- | --- | --- |\n| 1 | 2 | 3 |\n"
    headers, _ = parse_markdown_table(table)
    assert headers == ["Value", "Value_2", "column_3"]


def test_non_table_text_raises() -> None:
    with pytest.raises(ValueError):
        parse_markdown_table("Just a paragraph of text.")
