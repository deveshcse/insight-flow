"""Explorer AST lint for DataFrame/Series boolean context."""

from __future__ import annotations

import pytest

from app.connectors.pandas_explorer import (
    PandasExplorerError,
    lint_boolean_dataframe_context,
    validate_pandas_code,
)


def test_lint_if_df() -> None:
    hint = lint_boolean_dataframe_context("if df:\n    result = 1\n")
    assert hint and "boolean context" in hint


def test_lint_and_or() -> None:
    hint = lint_boolean_dataframe_context("result = df and df2\n")
    assert hint and "and" in hint.lower()


def test_validate_rejects_boolean_df() -> None:
    with pytest.raises(PandasExplorerError, match="AST lint"):
        validate_pandas_code("if df:\n    result = df.head()\n")


def test_empty_check_allowed() -> None:
    tree = validate_pandas_code("result = df.empty\n")
    assert tree is not None
