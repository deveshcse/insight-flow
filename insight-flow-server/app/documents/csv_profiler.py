from __future__ import annotations

import io
from typing import Any

import pandas as pd
from fastapi import HTTPException, status

SAMPLE_ROWS = 5
SAMPLE_VALUES_PER_COLUMN = 3


def _jsonable(value: Any) -> Any:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, (pd.Timestamp, pd.Timedelta)):
        return str(value)
    if pd.isna(value):
        return None
    return value


def profile_csv_bytes(content: bytes) -> dict[str, Any]:
    """Build a lightweight dataset profile from CSV bytes."""
    if not content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file is empty",
        )

    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not parse CSV: {exc}",
        ) from exc

    if df.empty and len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV has no columns",
        )

    row_count = int(len(df))
    columns: list[dict[str, Any]] = []
    for name in df.columns:
        series = df[name]
        null_count = int(series.isna().sum())
        non_null = series.dropna()
        sample_values = [
            _jsonable(value) for value in non_null.head(SAMPLE_VALUES_PER_COLUMN).tolist()
        ]
        columns.append(
            {
                "name": str(name),
                "dtype": str(series.dtype),
                "null_count": null_count,
                "null_pct": round((null_count / row_count) * 100, 2) if row_count else 0.0,
                "unique_count": int(series.nunique(dropna=True)),
                "sample_values": sample_values,
            }
        )

    sample_rows = [
        {str(key): _jsonable(value) for key, value in row.items()}
        for row in df.head(SAMPLE_ROWS).to_dict(orient="records")
    ]

    return {
        "format": "csv",
        "row_count": row_count,
        "column_count": int(len(df.columns)),
        "duplicate_row_count": int(df.duplicated().sum()),
        "columns": columns,
        "sample_rows": sample_rows,
    }
