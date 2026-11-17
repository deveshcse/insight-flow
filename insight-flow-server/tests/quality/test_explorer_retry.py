"""Explorer self-repair: first attempt fails, second succeeds; both logged."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from app.agents.nodes import PandasAnalysis, csv_explorer_node


class _FakeStructured:
    def __init__(self, analyses: list[PandasAnalysis]) -> None:
        self._analyses = list(analyses)
        self.calls = 0

    def invoke(self, _messages: Any) -> PandasAnalysis:
        idx = min(self.calls, len(self._analyses) - 1)
        self.calls += 1
        return self._analyses[idx]


@pytest.fixture
def tiny_df() -> pd.DataFrame:
    return pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})


def test_explorer_retries_then_succeeds(tiny_df: pd.DataFrame) -> None:
    bad = PandasAnalysis(
        code='if df:\n    result = df\n',
        rationale="bad boolean",
        filters_used=[],
    )
    good = PandasAnalysis(
        code='result = df.groupby("a", as_index=False)["b"].sum()\n',
        rationale="ok",
        filters_used=[],
    )
    fake = _FakeStructured([bad, good])
    llm = MagicMock()
    llm.with_structured_output.return_value = fake

    state = {
        "question": "sum b by a",
        "plan_steps": ["aggregate"],
        "frames": [
            {
                "document_id": "d1",
                "filename": "t.csv",
                "alias": "df",
                "prep_profile": {
                    "shape": [3, 2],
                    "columns": [
                        {"name": "a", "dtype": "int64"},
                        {"name": "b", "dtype": "int64"},
                    ],
                    "data_quality_report": {
                        "summary": "No data-quality issues found.",
                        "issues_found": 0,
                        "applied": [],
                        "excluded_by_default": [],
                        "normalizations": [],
                        "implicit_filters": [],
                    },
                },
            }
        ],
        "steps": [],
        "hitl_approved": True,
    }

    with (
        patch("app.agents.nodes.get_chat_model", return_value=llm),
        patch("app.agents.nodes.get_settings") as settings,
    ):
        settings.return_value.explorer_max_retries = 2
        settings.return_value.critic_max_revisions = 1
        out = csv_explorer_node(state, dfs={"df": tiny_df})

    assert not out.get("error")
    assert out.get("query_result")
    steps = out.get("steps") or []
    explorer_steps = [s for s in steps if s.get("agent") == "csv_explorer"]
    assert any(s.get("status") == "retry" for s in explorer_steps)
    assert any(s.get("status") == "completed" for s in explorer_steps)
    assert fake.calls >= 2


def test_explorer_ast_lint_triggers_retry_payload(tiny_df: pd.DataFrame) -> None:
    """Boolean-context code is rejected before exec and surfaces as a retry hint."""
    bad = PandasAnalysis(
        code="result = df and df\n",
        rationale="bad",
        filters_used=[],
    )
    good = PandasAnalysis(
        code="result = len(df)\n",
        rationale="ok",
        filters_used=[],
    )
    fake = _FakeStructured([bad, good])
    llm = MagicMock()
    llm.with_structured_output.return_value = fake

    state = {
        "question": "how many rows",
        "plan_steps": ["count"],
        "frames": [
            {
                "filename": "t.csv",
                "alias": "df",
                "prep_profile": {"columns": [{"name": "a", "dtype": "int64"}]},
            }
        ],
        "steps": [],
        "hitl_approved": True,
    }

    with (
        patch("app.agents.nodes.get_chat_model", return_value=llm),
        patch("app.agents.nodes.get_settings") as settings,
        patch(
            "app.agents.nodes.execute_pandas_code",
            return_value={
                "code": "result = len(df)",
                "stdout": None,
                "result": {"type": "scalar", "value": 3},
            },
        ) as exec_mock,
    ):
        settings.return_value.explorer_max_retries = 2
        out = csv_explorer_node(state, dfs={"df": tiny_df})

    # First attempt fails on AST lint before execute; second succeeds via execute.
    assert out.get("error") == ""
    assert any(
        s.get("status") == "retry" and "AST lint" in str(s.get("detail"))
        for s in (out.get("steps") or [])
    )
    assert exec_mock.call_count == 1  # only the successful attempt reaches exec
    assert any(s.get("status") == "completed" for s in (out.get("steps") or []))
