"""Unit tests for markdown full-file profile helpers (no LLM)."""

from __future__ import annotations

from app.connectors.csv_prep import prepare_csv_bytes
from app.connectors.llm_file_profile import (
    cacheable_file_profile,
    cached_file_profile_from_document_profile,
    is_rate_limit_error,
    load_csv_as_text_table,
    markdown_documents_from_table,
    merge_chunk_verdicts,
    merge_ranges,
    pack_parts_into_batches,
    profile_file_with_llm,
    rate_limit_retry_seconds,
    slice_rows_by_ranges,
    subtract_ranges,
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


def test_rate_limit_helpers_parse_retry_hint() -> None:
    err = Exception(
        "429 RESOURCE_EXHAUSTED. Please retry in 10.931069649s."
    )
    assert is_rate_limit_error(err) is True
    assert 11.0 <= rate_limit_retry_seconds(err) <= 14.0
    assert is_rate_limit_error(Exception("404 NOT_FOUND")) is False


def test_prepare_csv_bytes_reuses_cached_file_profile() -> None:
    raw = b"name,amount\nAda,10\nBob,20\nCharlie,30\n"
    cached = cacheable_file_profile(
        {
            "analysis_status": "partial",
            "usable_row_ranges": [{"start": 0, "end": 2}],
            "ignored_row_ranges": [{"start": 2, "end": 3}],
            "findings": ["tail junk"],
            "data_handling": "Data handling: use first two rows.",
            "needs_user_confirm": False,
            "assumptions": [],
        }
    )
    df, profile = prepare_csv_bytes(
        raw,
        filename="x.csv",
        cached_file_profile=cached,
        file_profile_use_llm=True,  # would call LLM if cache ignored
    )
    assert len(df) == 2
    assert profile["analysis_status"] == "partial"
    assert "reused cached STEP 0 file_profile" in (profile.get("assumptions") or [])
    nested = {"file_profile": cached, "row_count": 3}
    assert cached_file_profile_from_document_profile(nested)["analysis_status"] == (
        "partial"
    )


def test_pack_parts_into_sequential_batches() -> None:
    parts = [
        {
            "metadata": {"row_start": i * 10, "row_end": (i + 1) * 10, "part": i + 1},
            "markdown": ("row-data-" * 200) + f"-part-{i}",
        }
        for i in range(20)
    ]
    envelope = {
        "filename": "big.csv",
        "header": ["a", "b"],
        "total_data_rows": 200,
        "column_count": 2,
        "document_parts": 20,
        "instruction": "",
    }
    batches = pack_parts_into_batches(parts, envelope=envelope, max_chars=8_000)
    assert len(batches) > 1
    assert sum(len(b) for b in batches) == 20
    # Contiguous cover — no skipped parts.
    flat = [p["metadata"]["part"] for b in batches for p in b]
    assert flat == list(range(1, 21))


def test_merge_chunk_verdicts_full_cover_ready() -> None:
    merged = merge_chunk_verdicts(
        [
            {
                "analysis_status": "ready",
                "usable_row_ranges": [{"start": 0, "end": 100}],
                "ignored_row_ranges": [],
                "findings": [],
                "data_handling": "Data handling: batch A clean",
                "needs_user_confirm": False,
                "assumptions": [],
            },
            {
                "analysis_status": "ready",
                "usable_row_ranges": [{"start": 100, "end": 200}],
                "ignored_row_ranges": [],
                "findings": [],
                "data_handling": "Data handling: batch B clean",
                "needs_user_confirm": False,
                "assumptions": [],
            },
        ],
        total_rows=200,
    )
    assert merged["analysis_status"] == "ready"
    assert merged["usable_row_ranges"] == [{"start": 0, "end": 200}]
    assert merged["profile_batches"] == 2


def test_merge_prefers_ignored_over_usable() -> None:
    assert merge_ranges([{"start": 0, "end": 10}, {"start": 8, "end": 15}]) == [
        {"start": 0, "end": 15}
    ]
    assert subtract_ranges(
        [{"start": 0, "end": 20}], [{"start": 5, "end": 10}]
    ) == [{"start": 0, "end": 5}, {"start": 10, "end": 20}]
    merged = merge_chunk_verdicts(
        [
            {
                "analysis_status": "partial",
                "usable_row_ranges": [{"start": 0, "end": 50}],
                "ignored_row_ranges": [{"start": 40, "end": 50}],
                "findings": ["totals"],
                "data_handling": "Data handling: ignore totals",
                "needs_user_confirm": True,
                "assumptions": [],
            }
        ],
        total_rows=50,
    )
    assert merged["analysis_status"] == "partial"
    assert merged["usable_row_ranges"] == [{"start": 0, "end": 40}]
    assert merged["needs_user_confirm"] is True
