"""Helpers for deterministic chart specs from explorer results."""

from __future__ import annotations

import re
from typing import Any

PIE_HINT = re.compile(
    r"share|proportion|percent|%|distribution|composition|breakdown|"
    r"gender|category|segment|each|among|across|by\s+\w+",
    re.I,
)


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def column_mostly_numeric(rows: list[dict[str, Any]], key: str) -> bool:
    values = [row.get(key) for row in rows]
    numeric = [v for v in values if is_number(v)]
    present = [v for v in values if v is not None]
    if not present:
        return False
    return len(numeric) / len(present) >= 0.8


def pick_category_key(
    columns: list[str], rows: list[dict[str, Any]]
) -> str | None:
    for c in columns:
        if not column_mostly_numeric(rows, c):
            return c
    return None


def looks_temporal(x_key: str, rows: list[dict[str, Any]]) -> bool:
    if re.search(r"date|year|month|time|period|week|day", x_key, re.I):
        return True
    sample = [str(row.get(x_key, "")) for row in rows[:5]]
    return any(re.search(r"^\d{4}(-\d{2})?", s) for s in sample)


def pick_chart_type(
    *,
    x_key: str,
    y_keys: list[str],
    rows: list[dict[str, Any]],
    question: str | None = None,
    requested_type: str | None = None,
) -> str:
    """Deprecated wrapper — use decide_chart_type. Kept for import stability."""
    from app.agents.chart_type_decision import decide_chart_type

    return decide_chart_type(
        question=question,
        x_key=x_key,
        y_keys=y_keys,
        rows=rows,
        requested_type=requested_type,
    ).type


def wants_pie(question: str | None, x_key: str, n: int) -> bool:
    if n > 6:
        return False
    blob = f"{question or ''} {x_key}"
    if PIE_HINT.search(blob):
        return True
    # Binary / ternary category totals read best as pie.
    return n <= 3


def with_pie_keys(
    spec: dict[str, Any], *, name_key: str, value_key: str
) -> dict[str, Any]:
    if spec.get("type") != "pie":
        return spec
    return {**spec, "name_key": name_key, "value_key": value_key}


def rows_from_result(query_result: dict[str, Any] | None) -> list[dict[str, Any]]:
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
    if kind in {"series", "dataframe", "list"}:
        return [
            item
            for item in (payload.get("rows") or [])
            if isinstance(item, dict)
        ]
    return []
