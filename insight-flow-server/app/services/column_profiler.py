"""Selection-time CSV column profiling with LLM descriptions."""

from __future__ import annotations

import json
import re
from typing import Any

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.connectors.csv_prep import (
    DATE_HINT,
    TOTAL_HINT,
    _detect_long_format,
    _format_profile_text,
    _infer_role,
    _jsonable,
)
from app.llm.provider import get_chat_model

SAMPLE_ROWS = 50
SAMPLE_VALUES_PER_COLUMN = 8
# Auto-ignore columns where this fraction of cells are empty / N/A / "-".
MOSTLY_EMPTY_COLUMN_FRAC = 0.7

COLUMN_DESCRIBE_SYSTEM = """You profile CSV columns for a data analyst.
Given column stats and sample rows (and optional user_context about the file),
write a short plain-language description (1 sentence, under 20 words) of what
each column means. Prefer user_context when it clarifies business meaning.
For unnamed or unclear headers, also suggest a concise snake_case or Title Case display_name.
Do not invent business facts that are not supported by the samples or user_context.
Return one entry per column, keyed by the exact original_name provided."""


class ColumnDescriptionItem(BaseModel):
    original_name: str
    description: str = Field(description="Short column meaning")
    suggested_display_name: str | None = Field(
        default=None,
        description="Optional better display name, especially for Unnamed columns",
    )


class ColumnDescriptionBatch(BaseModel):
    columns: list[ColumnDescriptionItem]


def scan_csv_columns(df: pd.DataFrame) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Deterministic scan: keep all columns, flag junk as ignored."""
    work = df.copy()
    work.columns = [str(c).strip() for c in work.columns]
    notes: list[str] = []
    warnings: list[str] = []

    # Soft-clean string cells without dropping columns yet.
    for c in list(work.select_dtypes(exclude="number").columns):
        work[c] = work[c].astype("string").str.strip()

    coerced = work.copy()
    for c in list(coerced.select_dtypes(exclude="number").columns):
        cleaned = coerced[c].str.replace(r"[,$%\s]", "", regex=True)
        num = pd.to_numeric(cleaned, errors="coerce")
        denom = max(int(coerced[c].notna().sum()), 1)
        ok = float(num.notna().sum()) / denom
        if ok >= 0.8:
            coerced[c] = num

    for c in list(coerced.select_dtypes(exclude="number").columns):
        if DATE_HINT.search(str(c)):
            parsed = pd.to_datetime(coerced[c], errors="coerce")
            if float(parsed.notna().mean()) > 0.8:
                coerced[c] = parsed
                notes.append(f"Column '{c}' looks like dates.")

    columns: list[dict[str, Any]] = []
    for position, c in enumerate(work.columns):
        original = str(c)
        series = coerced[c] if c in coerced.columns else work[c]
        null_count = int(series.isna().sum())
        unique_count = int(series.nunique(dropna=True))
        role = _infer_role(series)
        sample_values = [
            _jsonable(v) for v in series.dropna().unique()[:SAMPLE_VALUES_PER_COLUMN]
        ]

        is_ignored = False
        ignore_reason: str | None = None
        raw_series = work[c]
        empty_mask = raw_series.isna()
        if not empty_mask.all():
            as_str = raw_series.astype("string").fillna("")
            empty_mask = empty_mask | as_str.str.strip().eq("")
            empty_mask = empty_mask | as_str.str.fullmatch(
                r"(?i)n/?a|null|none|nil|-|—|\.+"
            ).fillna(False)
        empty_frac = float(empty_mask.mean()) if len(raw_series) else 1.0

        if original.startswith("Unnamed") or re.match(r"^Unnamed:\s*\d+$", original):
            is_ignored = True
            ignore_reason = "Unnamed header — likely an empty or index column"
        elif empty_frac >= 1.0 or int(raw_series.isna().all()):
            is_ignored = True
            ignore_reason = "Column is entirely empty"
        elif empty_frac >= MOSTLY_EMPTY_COLUMN_FRAC:
            is_ignored = True
            ignore_reason = (
                f"Column is mostly empty ({empty_frac:.0%} blank/N/A/- cells)"
            )

        if not is_ignored and not pd.api.types.is_numeric_dtype(series):
            hits = [
                str(v)
                for v in series.dropna().unique()
                if TOTAL_HINT.search(str(v))
            ]
            if hits:
                warnings.append(
                    f"Column '{original}' has possible total/summary values: {hits[:10]}"
                )

        columns.append(
            {
                "position": position,
                "original_name": original,
                "display_name": original,
                "description": None,
                "dtype": str(series.dtype),
                "role": role,
                "null_count": null_count,
                "unique_count": unique_count,
                "sample_values": sample_values,
                "is_ignored": is_ignored,
                "ignore_reason": ignore_reason,
                # Analyst-facing aliases used in prep_profile / LLM payloads
                "name": original,
                "missing": null_count,
                "unique": unique_count,
                "values": sample_values
                if role in {"category", "text"} or unique_count <= 25
                else None,
            }
        )
        if pd.api.types.is_numeric_dtype(series) and series.notna().any():
            columns[-1]["min"] = _jsonable(series.min())
            columns[-1]["max"] = _jsonable(series.max())

    active_for_long = [c for c in columns if not c["is_ignored"]]
    long_format = _detect_long_format(
        [
            {
                "name": c["original_name"],
                "dtype": c["dtype"],
                "missing": c["null_count"],
                "unique": c["unique_count"],
                "role": c["role"],
            }
            for c in active_for_long
        ]
    )

    sample_rows = [
        {str(k): _jsonable(v) for k, v in row.items()}
        for row in work.head(SAMPLE_ROWS)
        .astype(object)
        .where(pd.notnull(work.head(SAMPLE_ROWS)), None)
        .to_dict(orient="records")
    ]

    analyst_columns = [
        {
            "name": c["original_name"],
            "dtype": c["dtype"],
            "missing": c["null_count"],
            "unique": c["unique_count"],
            "role": c["role"],
            **(
                {"values": c["values"]}
                if c.get("values") is not None
                else {}
            ),
            **(
                {"min": c["min"], "max": c["max"]}
                if "min" in c
                else {}
            ),
        }
        for c in columns
        if not c["is_ignored"]
    ]

    profile_text = _format_profile_text(
        work[[c["original_name"] for c in columns if not c["is_ignored"]]]
        if any(not c["is_ignored"] for c in columns)
        else work,
        notes,
        warnings,
        analyst_columns,
    )

    profile: dict[str, Any] = {
        "format": "csv",
        "shape": [int(work.shape[0]), int(sum(1 for c in columns if not c["is_ignored"]))],
        "row_count": int(work.shape[0]),
        "column_count": int(sum(1 for c in columns if not c["is_ignored"])),
        "duplicate_row_count": int(work.duplicated().sum()),
        "notes": notes,
        "warnings": warnings,
        "long_format": long_format,
        "columns": [
            {
                "name": c["original_name"],
                "dtype": c["dtype"] or "unknown",
                "null_count": c["null_count"],
                "null_pct": round(
                    (c["null_count"] / max(int(work.shape[0]), 1)) * 100, 2
                ),
                "unique_count": c["unique_count"],
                "sample_values": c["sample_values"],
            }
            for c in columns
        ],
        "sample_rows": sample_rows,
        "profile_text": profile_text,
    }
    return columns, profile


def enrich_columns_with_llm(
    columns: list[dict[str, Any]],
    *,
    sample_rows: list[dict[str, Any]],
    filename: str,
    user_context: str | None = None,
) -> list[dict[str, Any]]:
    """Attach LLM descriptions (and optional display_name suggestions)."""
    payload_columns = [
        {
            "original_name": c["original_name"],
            "dtype": c.get("dtype"),
            "role": c.get("role"),
            "null_count": c.get("null_count"),
            "unique_count": c.get("unique_count"),
            "sample_values": (c.get("sample_values") or [])[:5],
            "is_ignored": c.get("is_ignored"),
            "ignore_reason": c.get("ignore_reason"),
        }
        for c in columns
    ]
    payload: dict[str, Any] = {
        "filename": filename,
        "columns": payload_columns,
        "sample_rows": sample_rows[:SAMPLE_ROWS],
    }
    context = str(user_context or "").strip()
    if context:
        payload["user_context"] = context[:4_000]
    llm = get_chat_model(temperature=0.2)
    structured = llm.with_structured_output(ColumnDescriptionBatch)
    try:
        batch: ColumnDescriptionBatch = structured.invoke(
            [
                SystemMessage(content=COLUMN_DESCRIBE_SYSTEM),
                HumanMessage(content=json.dumps(payload, default=str)),
            ]
        )
    except Exception:  # noqa: BLE001
        return columns

    by_name = {
        item.original_name: item
        for item in batch.columns
        if item.original_name
    }
    enriched: list[dict[str, Any]] = []
    for col in columns:
        item = by_name.get(col["original_name"])
        next_col = dict(col)
        if item:
            desc = (item.description or "").strip()
            if desc:
                next_col["description"] = desc
            suggested = (item.suggested_display_name or "").strip()
            if (
                suggested
                and col.get("is_ignored")
                and str(col["original_name"]).startswith("Unnamed")
            ):
                # Suggestion only — still ignored until the user opts in.
                next_col["display_name"] = suggested
        enriched.append(next_col)
    return enriched


def profile_csv_for_columns(
    csv_bytes: bytes,
    *,
    filename: str,
    user_context: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from io import BytesIO

    df = pd.read_csv(BytesIO(csv_bytes))
    columns, profile = scan_csv_columns(df)
    columns = enrich_columns_with_llm(
        columns,
        sample_rows=profile.get("sample_rows") or [],
        filename=filename,
        user_context=user_context,
    )
    context = str(user_context or "").strip()
    if context:
        profile["user_context"] = context
    return columns, profile
