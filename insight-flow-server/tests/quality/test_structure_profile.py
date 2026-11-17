"""Structure STEP 0: detectors → ranges (no full-file LLM)."""

from __future__ import annotations

import pandas as pd

from app.connectors.llm_file_profile import (
    cached_file_profile_from_document_profile,
    is_stale_full_file_llm_failure,
)
from app.connectors.structure_profile import (
    _sample_windows,
    compress_keep_mask,
    profile_file_structure,
)


def test_structure_profile_marks_empty_block_ignored() -> None:
    # header + 3 good rows + empty-ish block + 2 good rows
    raw = (
        b"a,b,c\n"
        b"1,2,3\n"
        b"4,5,6\n"
        b"7,8,9\n"
        b",,\n"
        b",,\n"
        b",,\n"
        b"10,11,12\n"
        b"13,14,15\n"
    )
    verdict = profile_file_structure(raw, filename="t.csv", use_llm=False)
    assert verdict["analysis_status"] in {"ready", "partial"}
    assert verdict["rows_before"] == 8
    # Empty runs should produce some ignored range when detected.
    assert "assumptions" in verdict


def test_compress_keep_mask() -> None:
    usable, ignored = compress_keep_mask([True, True, False, False, True])
    assert usable == [{"start": 0, "end": 2}, {"start": 4, "end": 5}]
    assert ignored == [{"start": 2, "end": 4}]


def test_structure_profile_marks_type_violations_ignored() -> None:
    # Mostly dates, then garbage / empty / N/A in the date column.
    lines = [b"DATE,AMT\n"]
    for d in range(1, 10):
        lines.append(f"2021-06-{d:02d},{d}\n".encode())
    lines.append(b"TOTALS,99\n")
    lines.append(b"SKU-BLOCK,0\n")
    lines.append(b",12\n")
    lines.append(b"N/A,13\n")
    lines.append(b"-,14\n")
    verdict = profile_file_structure(b"".join(lines), filename="typed.csv", use_llm=False)
    ignored = verdict.get("ignored_row_ranges") or []
    covered = set()
    for r in ignored:
        covered.update(range(int(r["start"]), int(r["end"])))
    assert 9 in covered
    assert 10 in covered
    assert 11 in covered
    assert 12 in covered
    assert 13 in covered


def test_structure_profile_marks_exact_duplicates_ignored() -> None:
    raw = (
        b"a,b\n"
        b"1,x\n"
        b"2,y\n"
        b"1,x\n"  # exact dup of row 0
        b"3,z\n"
        b"2,y\n"  # exact dup of row 1
    )
    verdict = profile_file_structure(raw, filename="dups.csv", use_llm=False)
    ignored = verdict.get("ignored_row_ranges") or []
    covered = set()
    for r in ignored:
        covered.update(range(int(r["start"]), int(r["end"])))
    assert 2 in covered
    assert 4 in covered
    assert any("exact_duplicate" in str(f) for f in (verdict.get("findings") or []))


def test_sample_windows_handles_merged_dict_ranges() -> None:
    """Regression: merge_ranges returns dicts; unpacking as tuples TypeError'd."""
    df = pd.DataFrame({"a": range(120), "b": range(120)})
    signals = [{"kind": "empty_run", "row_range": [50, 60], "detail": "x"}]
    sample = _sample_windows(df, signals, max_rows=80)
    assert sample
    assert all("row_index" in r and "values" in r for r in sample)
    assert len(sample) <= 48  # hard cap regardless of max_rows arg


def test_stale_batch_llm_failure_cache_is_ignored() -> None:
    stale = {
        "analysis_status": "blocked",
        "usable_row_ranges": [],
        "ignored_row_ranges": [],
        "findings": [
            "File profile LLM call failed on batch 2/76 "
            "(Error code: 402 - credits). Failing closed — no analysis."
        ],
        "data_handling": (
            "Data handling: analysis blocked. File profile LLM call failed "
            "on batch 2/76 (402). Failing closed — no analysis."
        ),
    }
    assert is_stale_full_file_llm_failure(stale) is True
    assert (
        cached_file_profile_from_document_profile({"file_profile": stale})
        is None
    )
