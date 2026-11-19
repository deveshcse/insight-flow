"""TPM caps for LLM prompt payloads."""

from __future__ import annotations

from app.agents.frames import frames_catalog
from app.agents.llm_payloads import (
    PROFILE_TEXT_CHARS,
    RESULT_ROWS,
    slim_asked_questions,
    slim_code,
    slim_query_result,
)


def test_frames_catalog_truncates_profile_and_columns() -> None:
    fat_text = "x" * (PROFILE_TEXT_CHARS + 500)
    columns = [
        {
            "name": f"col_{i}",
            "dtype": "object",
            "categorical_values": [f"v{j}" for j in range(40)],
            "description": "d" * 400,
        }
        for i in range(80)
    ]
    catalog = frames_catalog(
        [
            {
                "document_id": "doc-1",
                "filename": "wide.csv",
                "alias": "df",
                "prep_profile": {
                    "shape": [100, 80],
                    "profile_text": fat_text,
                    "user_context": "ctx " * 400,
                    "columns": columns,
                    "sample_rows": [
                        {f"col_{i}": "cell" * 50 for i in range(80)}
                    ],
                    "data_quality_report": {
                        "summary": "s" * 2000,
                        "data_handling": "h" * 2000,
                        "residual_signals": [
                            {"kind": f"k{i}", "detail": "z" * 200} for i in range(20)
                        ],
                    },
                },
            }
        ]
    )
    assert len(catalog) == 1
    frame = catalog[0]
    assert len(frame["profile_text"]) <= PROFILE_TEXT_CHARS
    assert len(frame["columns"]) <= 48
    assert len(frame["columns"][0]["categorical_values"]) <= 8
    assert len(frame["data_quality_report"]["residual_signals"]) <= 8


def test_slim_query_result_caps_rows_and_code() -> None:
    rows = [{"a": "v" * 300, "b": i} for i in range(RESULT_ROWS + 25)]
    slim = slim_query_result(
        {
            "code": "print(1)\n" * 4000,
            "result": {"type": "dataframe", "rows": rows, "row_count": len(rows)},
        }
    )
    nested = slim["result"]
    assert len(nested["rows"]) == RESULT_ROWS
    assert nested["rows_truncated"] is True
    assert len(slim["code"]) < len("print(1)\n" * 4000)


def test_slim_asked_keeps_newest() -> None:
    asked = [f"q{i}" for i in range(40)]
    slim = slim_asked_questions(asked)
    assert slim == asked[-24:]
    assert slim_code("") is None
