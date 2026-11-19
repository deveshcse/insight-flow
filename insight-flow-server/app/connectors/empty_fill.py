"""Apply per-column empty-cell fill policies during CSV prep."""

from __future__ import annotations

from typing import Any

import pandas as pd

EMPTY_FILL_STRATEGIES = frozenset(
    {
        "leave",
        "constant",
        "mean",
        "median",
        "mode",
        "zero",
        "empty_string",
        "other",
    }
)
NUMERIC_ONLY_STRATEGIES = frozenset({"mean", "median", "zero"})
CATEGORICAL_OTHER_LABEL = "Other"


def normalize_empty_fill_strategy(raw: Any) -> str:
    value = str(raw or "leave").strip().lower()
    return value if value in EMPTY_FILL_STRATEGIES else "leave"


def apply_empty_fills(
    work: pd.DataFrame,
    column_config: list[dict[str, Any]],
    notes: list[str],
) -> tuple[pd.DataFrame, list[str]]:
    """Fill NaNs after ignore/rename + type coercion. Ignored columns are skipped."""
    if work.empty or not column_config:
        return work, notes

    original_set = {str(c) for c in work.columns}
    for item in sorted(column_config, key=lambda x: int(x.get("position", 0))):
        if bool(item.get("is_ignored")):
            continue
        original = str(item.get("original_name") or "").strip()
        display = str(item.get("display_name") or original).strip() or original
        col_name = display if display in original_set else original
        if col_name not in work.columns:
            continue

        strategy = normalize_empty_fill_strategy(item.get("empty_fill_strategy"))
        if strategy == "leave":
            continue

        series = work[col_name]
        missing = int(series.isna().sum())
        if missing == 0:
            continue

        try:
            filled = _fill_series(
                series,
                strategy=strategy,
                constant_value=item.get("empty_fill_value"),
            )
        except ValueError as exc:
            notes.append(f"Empty fill skipped for '{col_name}': {exc}")
            continue

        work[col_name] = filled
        notes.append(
            f"Filled {missing} empty cell(s) in '{col_name}' via {strategy}."
        )
    return work, notes


def _fill_series(
    series: pd.Series,
    *,
    strategy: str,
    constant_value: Any,
) -> pd.Series:
    if strategy == "empty_string":
        return series.astype("string").fillna("")

    if strategy == "other":
        if pd.api.types.is_numeric_dtype(series):
            raise ValueError("other fill is for categorical/text columns")
        return series.astype("string").fillna(CATEGORICAL_OTHER_LABEL)

    if strategy == "zero":
        if not pd.api.types.is_numeric_dtype(series):
            raise ValueError("zero fill requires a numeric column")
        return series.fillna(0)

    if strategy == "constant":
        if constant_value is None or str(constant_value).strip() == "":
            raise ValueError("constant fill requires empty_fill_value")
        raw = constant_value
        if pd.api.types.is_numeric_dtype(series):
            try:
                raw = float(constant_value)
                if float(raw).is_integer():
                    raw = int(raw)
            except (TypeError, ValueError) as exc:
                raise ValueError("constant value is not numeric") from exc
        return series.fillna(raw)

    if strategy in {"mean", "median"}:
        if not pd.api.types.is_numeric_dtype(series):
            raise ValueError(f"{strategy} fill requires a numeric column")
        value = series.mean() if strategy == "mean" else series.median()
        if pd.isna(value):
            raise ValueError(f"cannot compute {strategy} (all empty)")
        return series.fillna(value)

    if strategy == "mode":
        modes = series.mode(dropna=True)
        if modes.empty:
            raise ValueError("cannot compute mode (all empty)")
        return series.fillna(modes.iloc[0])

    return series
