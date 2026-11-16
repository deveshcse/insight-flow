"""Deterministic STEP 0 CSV prep/profile (Data Analyst agent)."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

TOTAL_HINT = re.compile(
    r"total|all |overall|sum|grand|subtotal|average|mean", re.I
)
DATE_HINT = re.compile(r"date|time|day|month|period", re.I)


def prepare_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean common CSV problems and build an analyst profile."""
    work = df.copy()
    notes: list[str] = []
    warnings: list[str] = []

    work.columns = [str(c).strip() for c in work.columns]
    unnamed = [c for c in work.columns if str(c).startswith("Unnamed")]
    if unnamed:
        work = work.drop(columns=unnamed)
        notes.append(f"Dropped junk columns: {unnamed}")
    work = work.dropna(axis=1, how="all")

    for c in list(work.select_dtypes(exclude="number").columns):
        work[c] = work[c].astype("string").str.strip()

    for c in list(work.select_dtypes(exclude="number").columns):
        cleaned = work[c].str.replace(r"[,$%\s]", "", regex=True)
        num = pd.to_numeric(cleaned, errors="coerce")
        denom = max(int(work[c].notna().sum()), 1)
        ok = float(num.notna().sum()) / denom
        if ok >= 0.8:
            bad = work.loc[num.isna() & work[c].notna(), c]
            if len(bad):
                notes.append(
                    f"Column '{c}': {len(bad)} non-numeric cells turned into NaN. "
                    f"Values were: {bad.unique()[:10].tolist()}"
                )
            work[c] = num

    for c in list(work.select_dtypes(exclude="number").columns):
        if DATE_HINT.search(str(c)):
            parsed = pd.to_datetime(work[c], errors="coerce")
            if float(parsed.notna().mean()) > 0.8:
                work[c] = parsed
                notes.append(f"Column '{c}' converted to dates.")

    columns_profile: list[dict[str, Any]] = []
    for c in work.columns:
        s = work[c]
        entry: dict[str, Any] = {
            "name": str(c),
            "dtype": str(s.dtype),
            "missing": int(s.isna().sum()),
            "unique": int(s.nunique(dropna=True)),
            "role": _infer_role(s),
        }
        if (
            s.dtype == "object"
            or str(s.dtype).startswith("string")
            or entry["unique"] <= 25
        ):
            vals = s.dropna().unique()
            entry["values"] = [_jsonable(v) for v in vals[:25]]
        if pd.api.types.is_numeric_dtype(s) and s.notna().any():
            entry["min"] = _jsonable(s.min())
            entry["max"] = _jsonable(s.max())
        columns_profile.append(entry)

        if not pd.api.types.is_numeric_dtype(s):
            hits = [
                str(v)
                for v in s.dropna().unique()
                if TOTAL_HINT.search(str(v))
            ]
            if hits:
                warnings.append(
                    f"Column '{c}' has possible total/summary values: {hits[:10]}"
                )

    long_format = _detect_long_format(columns_profile)

    profile: dict[str, Any] = {
        "shape": [int(work.shape[0]), int(work.shape[1])],
        "row_count": int(work.shape[0]),
        "column_count": int(work.shape[1]),
        "duplicate_row_count": int(work.duplicated().sum()),
        "notes": notes,
        "warnings": warnings,
        "long_format": long_format,
        "columns": columns_profile,
        "sample_rows": [
            {str(k): _jsonable(v) for k, v in row.items()}
            for row in work.head(5)
            .astype(object)
            .where(pd.notnull(work.head(5)), None)
            .to_dict(orient="records")
        ],
        "profile_text": _format_profile_text(
            work, notes, warnings, columns_profile
        ),
    }
    return work, profile


def _infer_role(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if pd.api.types.is_numeric_dtype(series):
        return "number"
    if series.nunique(dropna=True) <= 25:
        return "category"
    return "text"


def _detect_long_format(columns: list[dict[str, Any]]) -> dict[str, Any] | None:
    measure_names = {"metric", "variable", "indicator", "item", "measure", "type"}
    value_names = {"value", "amount", "val"}
    names = {c["name"].lower(): c["name"] for c in columns}
    measure_col = next((names[n] for n in measure_names if n in names), None)
    value_col = next((names[n] for n in value_names if n in names), None)
    if measure_col and value_col:
        return {"measure_col": measure_col, "value_col": value_col}
    return None


def _format_profile_text(
    df: pd.DataFrame,
    notes: list[str],
    warnings: list[str],
    columns: list[dict[str, Any]],
) -> str:
    lines = [
        f"SHAPE: {df.shape}",
        f"DUPLICATE ROWS: {int(df.duplicated().sum())}",
        "NOTES:",
    ]
    if notes:
        lines.extend(f"  {n}" for n in notes)
    else:
        lines.append("  (none)")
    lines.append("")
    for c in columns:
        line = (
            f"{c['name']} | {c['dtype']} | missing={c['missing']} "
            f"| unique={c['unique']} | role={c['role']}"
        )
        if c.get("values") is not None:
            line += f" | values={c['values']}"
        if "min" in c:
            line += f" | min={c['min']} max={c['max']}"
        lines.append(line)
    for w in warnings:
        lines.append(f"WARNING: {w}")
    lines.append("\nFIRST 5 ROWS:")
    lines.append(df.head().to_string())
    return "\n".join(lines)


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # noqa: BLE001
            return str(value)
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:  # noqa: BLE001
            pass
    return str(value)
