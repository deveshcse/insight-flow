"""Whitelisted, validated cleaning operations (no LLM-written pandas)."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from app.connectors.quality.types import AppliedFix, FixOp, QualityIssue

_CURRENCY_OR_SEP = re.compile(r"[,$€£¥%\s]")
_ALLOWED_OPS: set[str] = {
    "drop_rows",
    "split_segments",
    "realign_columns",
    "coerce_numeric",
    "normalize_categories",
    "exclude_duplicate_segment",
    "flag_rows",
}


class FixValidationError(ValueError):
    """Raised when a proposed fix has invalid parameters."""


def apply_fix(
    df: pd.DataFrame,
    issue: QualityIssue,
    *,
    auto_applied: bool,
) -> tuple[pd.DataFrame, AppliedFix, list[int]]:
    """Apply one whitelisted fix. Returns (df, log entry, newly flagged indices)."""
    proposed = issue.get("proposed_fix") or {}
    op = str(proposed.get("op") or "")
    params = dict(proposed.get("params") or {})
    if op not in _ALLOWED_OPS:
        raise FixValidationError(f"Unsupported fix op: {op}")

    rows_before = int(len(df))
    flagged: list[int] = []
    work = df.copy()
    reason = str(
        (issue.get("evidence") or {}).get("reason")
        or issue.get("kind")
        or op
    )

    if op == "drop_rows":
        work = _drop_rows(work, params)
    elif op == "split_segments":
        work = _split_segments(work, params)
    elif op == "realign_columns":
        work = _realign_columns(work, params)
    elif op == "coerce_numeric":
        work = _coerce_numeric(work, params)
    elif op == "normalize_categories":
        work = _normalize_categories(work, params)
    elif op == "exclude_duplicate_segment":
        work = _exclude_duplicate_segment(work, params)
    elif op == "flag_rows":
        work, flagged = _flag_rows(work, params)
    else:
        raise FixValidationError(f"Unsupported fix op: {op}")

    log: AppliedFix = {
        "op": op,  # type: ignore[typeddict-item]
        "params": params,
        "reason": reason,
        "risk": issue.get("risk") or "safe",  # type: ignore[typeddict-item]
        "confidence": float(issue.get("confidence") or 0),
        "rows_before": rows_before,
        "rows_after": int(len(work)),
        "auto_applied": auto_applied,
        "warning": "" if auto_applied else "Applied with caution / default policy",
    }
    return work, log, flagged


def validate_fix_params(op: FixOp | str, params: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize parameters for a whitelist op."""
    if op not in _ALLOWED_OPS:
        raise FixValidationError(f"Unsupported fix op: {op}")
    params = dict(params or {})
    if op in {"drop_rows", "exclude_duplicate_segment", "flag_rows", "split_segments"}:
        row_range = params.get("row_range")
        row_indices = params.get("row_indices")
        if row_range is None and row_indices is None:
            raise FixValidationError(f"{op} requires row_range or row_indices")
        if row_range is not None:
            params["row_range"] = _normalize_range(row_range)
        if row_indices is not None:
            params["row_indices"] = [int(i) for i in row_indices]
    if op == "realign_columns":
        if "row_range" not in params:
            raise FixValidationError("realign_columns requires row_range")
        params["row_range"] = _normalize_range(params["row_range"])
        shift = int(params.get("shift") or params.get("column_shift") or 0)
        if shift == 0:
            raise FixValidationError("realign_columns requires non-zero shift")
        params["shift"] = shift
    if op in {"coerce_numeric", "normalize_categories"}:
        cols = params.get("columns") or params.get("column")
        if not cols:
            raise FixValidationError(f"{op} requires columns")
        if isinstance(cols, str):
            cols = [cols]
        params["columns"] = [str(c) for c in cols]
    return params


def _normalize_range(row_range: Any) -> list[int]:
    if not isinstance(row_range, (list, tuple)) or len(row_range) != 2:
        raise FixValidationError("row_range must be [start, end)")
    start, end = int(row_range[0]), int(row_range[1])
    if end < start:
        raise FixValidationError("row_range end must be >= start")
    return [start, end]


def _positions_from_params(df: pd.DataFrame, params: dict[str, Any]) -> list[int]:
    positions: set[int] = set()
    if params.get("row_indices") is not None:
        for i in params["row_indices"]:
            pos = int(i)
            if 0 <= pos < len(df):
                positions.add(pos)
    if params.get("row_range") is not None:
        start, end = _normalize_range(params["row_range"])
        for pos in range(max(0, start), min(len(df), end)):
            positions.add(pos)
    return sorted(positions)


def _drop_rows(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    params = validate_fix_params("drop_rows", params)
    positions = set(_positions_from_params(df, params))
    if not positions:
        return df
    keep = [i for i in range(len(df)) if i not in positions]
    return df.iloc[keep].reset_index(drop=True)


def _exclude_duplicate_segment(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    # Same mechanics as drop_rows but semantically a segment exclusion.
    return _drop_rows(df, validate_fix_params("exclude_duplicate_segment", params))


def _split_segments(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    """Keep the primary segment (before first boundary); drop later stacked tables.

    Params: row_range = boundary region OR keep_range = [start, end) to retain.
    """
    params = validate_fix_params("split_segments", params)
    if params.get("keep_range"):
        start, end = _normalize_range(params["keep_range"])
        return df.iloc[max(0, start) : min(len(df), end)].reset_index(drop=True)
    start, end = params["row_range"]
    # Default: keep rows before the suspicious boundary start.
    return df.iloc[: max(0, start)].reset_index(drop=True)


def _realign_columns(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    params = validate_fix_params("realign_columns", params)
    start, end = params["row_range"]
    shift = int(params["shift"])
    work = df.copy()
    cols = list(work.columns)
    n = len(cols)
    for pos in range(max(0, start), min(len(work), end)):
        values = work.iloc[pos].tolist()
        if shift > 0:
            new_vals = [None] * shift + values[: n - shift]
        else:
            s = abs(shift)
            new_vals = values[s:] + [None] * s
        for i, col in enumerate(cols):
            work.iat[pos, i] = new_vals[i]
    return work


def _coerce_numeric(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    params = validate_fix_params("coerce_numeric", params)
    work = df.copy()
    for col in params["columns"]:
        if col not in work.columns:
            continue
        cleaned = work[col].astype("string").str.replace(_CURRENCY_OR_SEP, "", regex=True)
        work[col] = pd.to_numeric(cleaned, errors="coerce")
    return work


def _normalize_categories(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    validated = validate_fix_params("normalize_categories", params)
    work = df.copy()
    merged_out: dict[str, dict[str, list[str]]] = {}
    for col in validated["columns"]:
        if col not in work.columns:
            continue
        series = work[col].astype("string")
        stripped = series.str.strip().str.replace(r"\s+", " ", regex=True)
        counts = stripped.dropna().value_counts()
        canon: dict[str, str] = {}
        groups: dict[str, list[str]] = {}
        for original, _count in counts.items():
            key = _cat_key(str(original))
            if not key:
                continue
            groups.setdefault(key, []).append(str(original).strip())
            if key not in canon:
                canon[key] = str(original).strip()
        work[col] = stripped.map(
            lambda v: canon.get(_cat_key(str(v)), v) if pd.notna(v) else v
        )
        merged_out[col] = {
            canon[k]: vals for k, vals in groups.items() if len(vals) > 1 and k in canon
        }
    validated["merged"] = {
        col: mapping for col, mapping in merged_out.items() if mapping
    }
    params.clear()
    params.update(validated)
    return work


def _flag_rows(
    df: pd.DataFrame, params: dict[str, Any]
) -> tuple[pd.DataFrame, list[int]]:
    params = validate_fix_params("flag_rows", params)
    positions = _positions_from_params(df, params)
    work = df.copy()
    flag_col = str(params.get("flag_column") or "_quality_flag")
    if flag_col not in work.columns:
        work[flag_col] = False
    for pos in positions:
        work.iat[pos, work.columns.get_loc(flag_col)] = True
    return work, positions


def _cat_key(value: str) -> str:
    text = value.strip().lower()
    text = re.sub(r"[\s\-_./\\]+", "", text)
    return re.sub(r"[^\w]", "", text)
