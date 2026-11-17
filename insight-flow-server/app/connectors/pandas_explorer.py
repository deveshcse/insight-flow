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


def chart_spec(
    kind: str,
    title: str,
    wide: Any,
    x_label: str = "",
    y_label: str = "",
    unit: str = "",
    notes: list[str] | None = None,
) -> dict[str, Any]:
    """Build a frontend chart dict from a wide DataFrame (index = x, cols = series).

    Provided in the sandbox so explorer code must not define helpers itself.
    """
    frame = wide
    if isinstance(frame, pd.Series):
        frame = frame.to_frame(name=str(frame.name or "value"))
    if not isinstance(frame, pd.DataFrame):
        raise PandasExplorerError("chart_spec expects a DataFrame or Series")

    chart_type = str(kind or "bar").lower()
    if chart_type in {"horizontal_bar", "grouped_bar", "histogram"}:
        chart_type = "bar"
    if chart_type not in {"bar", "line", "area", "pie", "table"}:
        chart_type = "bar"

    reset = frame.reset_index()
    x_key = str(reset.columns[0])
    y_keys = [str(c) for c in reset.columns[1:]]
    rows = reset.where(pd.notnull(reset), None).to_dict(orient="records")
    data = [{str(k): _jsonable(v) for k, v in row.items()} for row in rows][:50]

    payload: dict[str, Any] = {
        "type": chart_type,
        "title": title or None,
        "x_key": x_key,
        "y_keys": y_keys,
        "data": data,
        "notes": notes or [],
    }
    if x_label:
        payload["x_label"] = x_label
    if y_label or unit:
        payload["y_label"] = y_label
        payload["unit"] = unit
    if chart_type == "pie" and y_keys:
        payload["name_key"] = x_key
        payload["value_key"] = y_keys[0]
    return payload


def execute_pandas_code(
    df: pd.DataFrame | dict[str, pd.DataFrame],
    code: str,
    *,
    primary_alias: str = "df",
) -> dict[str, Any]:
    """Run explorer code against one DataFrame or a named multi-frame map."""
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

    if isinstance(df, dict):
        frames = {str(alias): frame.copy() for alias, frame in df.items()}
        primary = frames.get(primary_alias) or next(iter(frames.values()), None)
        if primary is None:
            raise PandasExplorerError("No DataFrames provided for analysis")
        local_ns: dict[str, Any] = {
            "pd": pd,
            "np": np,
            "re": re,
            "chart_spec": chart_spec,
            "result": None,
            **frames,
        }
        if "df" not in local_ns:
            local_ns["df"] = primary.copy()
        fallback_df = primary
    else:
        local_ns = {
            "df": df.copy(),
            "pd": pd,
            "np": np,
            "re": re,
            "chart_spec": chart_spec,
            "result": None,
        }
        fallback_df = df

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
                "row_count": int(len(fallback_df)),
                "column_count": int(fallback_df.shape[1]),
                "columns": list(fallback_df.columns.astype(str)),
            }

    preview = _to_preview(value)
    return {
        "code": code.strip(),
        "stdout": stdout.getvalue().strip() or None,
        "result": preview,
    }


def _is_chart_dict(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    return "type" in value and ("data" in value or "series" in value)


def _to_preview(value: Any) -> Any:
    if isinstance(value, pd.DataFrame):
        truncated = len(value) > MAX_RESULT_ROWS
        sample = value.head(MAX_RESULT_ROWS)
        rows = sample.where(pd.notnull(sample), None).to_dict(orient="records")
        return {
            "type": "dataframe",
            "columns": list(sample.columns.astype(str)),
            "row_count": int(len(value)),
            "rows": [{str(k): _jsonable(v) for k, v in row.items()} for row in rows],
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
    if _is_chart_dict(value):
        return {"type": "chart", "chart": _jsonable(value)}
    if isinstance(value, dict):
        return {"type": "dict", "value": {str(k): _jsonable(v) for k, v in value.items()}}
    return {"type": "scalar", "value": _jsonable(value)}


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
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
