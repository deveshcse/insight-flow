"""Restricted pandas execution for CSV Explorer agent."""

from __future__ import annotations

import ast
import io
import re
from contextlib import redirect_stdout
from typing import Any

import numpy as np
import pandas as pd

FORBIDDEN_NODES = (
    ast.Import,
    ast.ImportFrom,
    ast.With,
    ast.AsyncWith,
    ast.ClassDef,
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.Lambda,
    ast.Global,
    ast.Nonlocal,
    ast.Raise,
    ast.Try,
    ast.Delete,
)
FORBIDDEN_NAMES = {
    "open",
    "exec",
    "eval",
    "compile",
    "__import__",
    "input",
    "breakpoint",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "dir",
    "help",
    "memoryview",
    "exit",
    "quit",
    "plt",
    "pyplot",
    "matplotlib",
    "seaborn",
    "sns",
}
# Rendering belongs on the frontend — block pandas/matplotlib plot APIs.
FORBIDDEN_ATTRS = {
    "plot",
    "hist",
    "boxplot",
    "scatter",
    "pie",
    "area",
    "bar",
    "barh",
    "hexbin",
    "kde",
    "density",
    "show",
    "savefig",
    "imshow",
    "matshow",
}
MAX_RESULT_ROWS = 200


class PandasExplorerError(Exception):
    """Raised when generated pandas code is unsafe or fails."""


def load_dataframe(content: bytes) -> pd.DataFrame:
    if not content:
        raise PandasExplorerError("CSV content is empty")
    try:
        return pd.read_csv(io.BytesIO(content))
    except Exception as exc:  # noqa: BLE001
        raise PandasExplorerError(f"Failed to load CSV: {exc}") from exc


def schema_from_dataframe(df: pd.DataFrame) -> list[dict[str, str]]:
    return [{"name": str(col), "dtype": str(df[col].dtype)} for col in df.columns]


def validate_pandas_code(code: str) -> ast.Module:
    text = (code or "").strip()
    if not text:
        raise PandasExplorerError("Pandas code is empty")
    try:
        tree = ast.parse(text, mode="exec")
    except SyntaxError as exc:
        raise PandasExplorerError(f"Invalid Python: {exc}") from exc

    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN_NODES):
            raise PandasExplorerError(
                f"Disallowed syntax: {type(node).__name__}"
            )
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise PandasExplorerError(f"Disallowed name: {node.id}")
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("__"):
                raise PandasExplorerError("Dunder attribute access is not allowed")
            if node.attr in FORBIDDEN_ATTRS:
                raise PandasExplorerError(
                    f"Plotting is not allowed on the backend ({node.attr}). "
                    "Return tabular data in `result` for frontend charts."
                )
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_NAMES:
                raise PandasExplorerError(f"Disallowed call: {node.func.id}")
    return tree


def execute_pandas_code(df: pd.DataFrame, code: str) -> dict[str, Any]:
    tree = validate_pandas_code(code)
    safe_builtins = {
        "True": True,
        "False": False,
        "None": None,
        "abs": abs,
        "min": min,
        "max": max,
        "sum": sum,
        "len": len,
        "range": range,
        "enumerate": enumerate,
        "zip": zip,
        "sorted": sorted,
        "round": round,
        "int": int,
        "float": float,
        "str": str,
        "bool": bool,
        "list": list,
        "dict": dict,
        "set": set,
        "tuple": tuple,
        "isinstance": isinstance,
        "print": print,
    }
    local_ns: dict[str, Any] = {
        "df": df.copy(),
        "pd": pd,
        "np": np,
        "re": re,
        "result": None,
    }
    global_ns: dict[str, Any] = {"__builtins__": safe_builtins}

    stdout = io.StringIO()
    try:
        with redirect_stdout(stdout):
            exec(compile(tree, "<csv_explorer>", "exec"), global_ns, local_ns)  # noqa: S102
    except PandasExplorerError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise PandasExplorerError(f"Execution failed: {exc}") from exc

    value = local_ns.get("result", None)
    if value is None:
        printed = stdout.getvalue().strip()
        if printed:
            value = printed
        else:
            value = {
                "row_count": int(len(df)),
                "column_count": int(df.shape[1]),
                "columns": list(df.columns.astype(str)),
            }

    preview = _to_preview(value)
    return {
        "code": code.strip(),
        "stdout": stdout.getvalue().strip() or None,
        "result": preview,
    }


def _to_preview(value: Any) -> Any:
    if isinstance(value, pd.DataFrame):
        truncated = len(value) > MAX_RESULT_ROWS
        sample = value.head(MAX_RESULT_ROWS)
        return {
            "type": "dataframe",
            "columns": list(sample.columns.astype(str)),
            "row_count": int(len(value)),
            "rows": sample.where(pd.notnull(sample), None).to_dict(orient="records"),
            "truncated": truncated,
        }
    if isinstance(value, pd.Series):
        truncated = len(value) > MAX_RESULT_ROWS
        sample = value.head(MAX_RESULT_ROWS)
        return {
            "type": "series",
            "name": str(value.name) if value.name is not None else None,
            "row_count": int(len(value)),
            "rows": [
                {"index": _jsonable(idx), "value": _jsonable(val)}
                for idx, val in sample.items()
            ],
            "truncated": truncated,
        }
    if isinstance(value, (list, tuple)):
        items = list(value)
        truncated = len(items) > MAX_RESULT_ROWS
        return {
            "type": "list",
            "row_count": len(items),
            "rows": [_jsonable(item) for item in items[:MAX_RESULT_ROWS]],
            "truncated": truncated,
        }
    if isinstance(value, dict):
        return {"type": "dict", "value": {str(k): _jsonable(v) for k, v in value.items()}}
    return {"type": "scalar", "value": _jsonable(value)}


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:  # noqa: BLE001
            pass
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # noqa: BLE001
            return str(value)
    return str(value)
