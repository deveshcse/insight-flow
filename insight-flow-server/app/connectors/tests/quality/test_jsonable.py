"""Numpy scalars must become Python builtins for LangGraph msgpack."""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.connectors.jsonable import to_jsonable
from app.connectors.pandas_explorer import execute_pandas_code


def test_numpy_float64_becomes_builtin_float() -> None:
    value = to_jsonable(np.float64(1.5))
    assert value == 1.5
    assert type(value) is float


def test_numpy_int64_becomes_builtin_int() -> None:
    value = to_jsonable(np.int64(7))
    assert value == 7
    assert type(value) is int


def test_nested_numpy_scalars() -> None:
    payload = to_jsonable({"a": np.float64(2.0), "b": [np.int64(3)]})
    assert type(payload["a"]) is float
    assert type(payload["b"][0]) is int


def test_explorer_scalar_result_is_msgpack_safe() -> None:
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0]})
    out = execute_pandas_code({"df": df}, "result = df['x'].sum()\n")
    scalar = out["result"]["value"]
    assert type(scalar) is float
