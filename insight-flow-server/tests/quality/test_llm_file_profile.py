"""Unit tests for markdown full-file profile helpers (no LLM)."""

from __future__ import annotations

from app.connectors.csv_prep import prepare_csv_bytes
from app.connectors.llm_file_profile import (
    load_csv_as_text_table,
    markdown_documents_from_table,
    profile_file_with_llm,
    slice_rows_by_ranges,
    table_to_markdown,
)


def test_full_file_markdown_includes_every_row() -> None:
    raw = b"a,b\n1,2\n3,4\n5,6\n"
    header, data = load_csv_as_text_table(raw)
    md = table_to_markdown(header, data)
    assert md.count("\n") >= 4  # header + sep + 3 rows
    assert "5" in md and "6" in md
    docs = markdown_documents_from_table(header, data, filename="t.csv", rows_per_chunk=2)
    assert len(docs) == 2
    assert docs[0].metadata["row_start"] == 0
    assert docs[1].metadata["row_end"] == 3
    assert "<!-- row:2 -->" in docs[1].page_content


def test_slice_usable_ranges() -> None:
    data = [["a"], ["b"], ["c"], ["d"]]
    assert slice_rows_by_ranges(data, [{"start": 1, "end": 3}]) == [["b"], ["c"]]


def test_offline_profile_marks_ready() -> None:
    raw = b"name,amount\nAda,10\nBob,20\n"
    verdict = profile_file_with_llm(raw, filename="x.csv", use_llm=False)
    assert verdict["analysis_status"] == "ready"
    assert verdict["usable_row_ranges"] == [{"start": 0, "end": 2}]


def test_prepare_csv_bytes_offline_ready() -> None:
    raw = b"name,amount\nAda,10\nBob,20\n"
    df, profile = prepare_csv_bytes(
        raw, filename="x.csv", file_profile_use_llm=False
    )
    assert len(df) == 2
    assert profile["analysis_status"] == "ready"
    assert "Data handling" in (profile.get("data_handling") or profile["notes"][0])
