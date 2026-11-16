"""Deterministic rules for when to attach frontend chart specs."""

from __future__ import annotations

import re
from typing import Any

# Explicit ask OR multi-item comparison language.
CHART_QUESTION = re.compile(
    r"\b("
    r"chart|graph|plot|visuali[sz]e|visual|diagram|"
    r"show|display|compare|comparison|versus|vs\.?|"
    r"trend|over time|breakdown|distribution|share|"
    r"every|each|by\s+\w+|across|among|"
    r"sorted|rank(?:ing)?|top\s+\d+|bottom\s+\d+|highest|lowest"
    r")\b",
    re.I,
)

# Questions that are usually text-only even if they match a weak hint.
TEXT_ONLY = re.compile(
    r"\b("
    r"what are the columns|how many columns|how many rows|"
    r"what is the (file|schema)|describe the (file|dataset|schema)|"
    r"list (the )?columns|data types?"
    r")\b",
    re.I,
)


def question_wants_chart(question: str) -> bool:
    text = (question or "").strip()
    if not text:
        return False
    if TEXT_ONLY.search(text):
        return False
    return bool(CHART_QUESTION.search(text))


def result_is_chartable(query_result: dict[str, Any] | None) -> bool:
    if not query_result or not isinstance(query_result, dict):
        return False
    payload = query_result.get("result")
    if isinstance(payload, dict) and payload.get("type") == "chart":
        chart = payload.get("chart")
        data = chart.get("data") if isinstance(chart, dict) else None
        return isinstance(data, list) and len(data) >= 2
    rows = _rows_from_result(query_result)
    return len(rows) >= 2


def should_emit_charts(
    *, question: str, query_result: dict[str, Any] | None, existing: list[Any]
) -> bool:
    if existing:
        return False
    if not result_is_chartable(query_result):
        return False
    # Multi-row results are visual by default; question hints make it mandatory.
    rows = _rows_from_result(query_result)
    if question_wants_chart(question):
        return True
    return len(rows) >= 3


def charts_from_query_result(
    query_result: dict[str, Any] | None,
    *,
    title: str | None = None,
) -> list[dict[str, Any]]:
    """Build a simple bar/line/table chart from explorer output."""
    if not query_result:
        return []
    payload = query_result.get("result") if isinstance(query_result, dict) else None
    if not isinstance(payload, dict):
        return []

    kind = payload.get("type")
    if kind == "chart":
        chart = payload.get("chart")
        if isinstance(chart, dict) and chart.get("data"):
            if title and not chart.get("title"):
                chart = {**chart, "title": title}
            return [chart]
        return []

    if kind == "series":
        rows = [
            {
                "category": str(item.get("index")),
                "value": item.get("value"),
            }
            for item in (payload.get("rows") or [])
            if isinstance(item, dict)
        ]
        rows = [r for r in rows if _is_number(r.get("value"))][:50]
        if len(rows) < 2:
            return []
        return [
            {
                "type": "bar",
                "title": title or "Comparison",
                "x_key": "category",
                "y_keys": ["value"],
                "data": rows,
            }
        ]

    if kind == "dataframe":
        columns = [str(c) for c in (payload.get("columns") or [])]
        raw_rows = [
            row
            for row in (payload.get("rows") or [])
            if isinstance(row, dict)
        ][:50]
        if len(raw_rows) < 2 or not columns:
            return []
        x_key = _pick_category_key(columns, raw_rows) or columns[0]
        y_keys = [
            c
            for c in columns
            if c != x_key and _column_mostly_numeric(raw_rows, c)
        ]
        if not y_keys:
            # Fall back to a table when there are no numeric series.
            return [
                {
                    "type": "table",
                    "title": title or "Results",
                    "x_key": x_key,
                    "y_keys": [c for c in columns if c != x_key],
                    "data": raw_rows[:10],
                }
            ]
        chart_type = "line" if _looks_temporal(x_key, raw_rows) else "bar"
        return [
            {
                "type": chart_type,
                "title": title or "Comparison",
                "x_key": x_key,
                "y_keys": y_keys[:3],
                "data": raw_rows,
            }
        ]

    if kind == "list":
        rows = []
        for item in payload.get("rows") or []:
            if isinstance(item, dict):
                rows.append(item)
        if len(rows) < 2:
            return []
        columns = list(rows[0].keys())
        x_key = _pick_category_key(columns, rows) or columns[0]
        y_keys = [
            c for c in columns if c != x_key and _column_mostly_numeric(rows, c)
        ]
        if not y_keys:
            return []
        return [
            {
                "type": "bar",
                "title": title or "Comparison",
                "x_key": x_key,
                "y_keys": y_keys[:3],
                "data": rows[:50],
            }
        ]

    return []


def _rows_from_result(query_result: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not query_result or not isinstance(query_result, dict):
        return []
    payload = query_result.get("result")
    if not isinstance(payload, dict):
        return []
    kind = payload.get("type")
    if kind == "chart":
        chart = payload.get("chart")
        data = chart.get("data") if isinstance(chart, dict) else None
        return [row for row in (data or []) if isinstance(row, dict)]
    if kind == "series":
        return [
            item
            for item in (payload.get("rows") or [])
            if isinstance(item, dict)
        ]
    if kind in {"dataframe", "list"}:
        return [
            item
            for item in (payload.get("rows") or [])
            if isinstance(item, dict)
        ]
    return []


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _column_mostly_numeric(rows: list[dict[str, Any]], key: str) -> bool:
    values = [row.get(key) for row in rows]
    numeric = [v for v in values if _is_number(v)]
    present = [v for v in values if v is not None]
    if not present:
        return False
    return len(numeric) / len(present) >= 0.8


def _pick_category_key(
    columns: list[str], rows: list[dict[str, Any]]
) -> str | None:
    for c in columns:
        if not _column_mostly_numeric(rows, c):
            return c
    return None


def _looks_temporal(x_key: str, rows: list[dict[str, Any]]) -> bool:
    if re.search(r"date|year|month|time|period|week|day", x_key, re.I):
        return True
    sample = [str(row.get(x_key, "")) for row in rows[:5]]
    return any(re.search(r"^\d{4}(-\d{2})?", s) for s in sample)
