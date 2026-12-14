"""Deterministic rules for when to attach frontend chart specs."""

from __future__ import annotations

import re
from typing import Any
from uuid import uuid4

from app.agents.chart_rules_util import (
    column_mostly_numeric,
    is_number,
    pick_category_key,
    rows_from_result,
    with_pie_keys,
)
from app.agents.chart_type_decision import decide_chart_type


def stamp_chart_ids(charts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ensure every chart dict has a stable `id` for report dedupe."""
    stamped: list[dict[str, Any]] = []
    for chart in charts:
        if not isinstance(chart, dict):
            continue
        existing = str(chart.get("id") or "").strip()
        if existing:
            stamped.append(chart)
            continue
        stamped.append({**chart, "id": str(uuid4())})
    return stamped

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
    return len(rows_from_result(query_result)) >= 2


def should_emit_charts(
    *, question: str, query_result: dict[str, Any] | None, existing: list[Any]
) -> bool:
    if existing:
        return False
    if not result_is_chartable(query_result):
        return False
    rows = rows_from_result(query_result)
    if question_wants_chart(question):
        return True
    return len(rows) >= 3


def charts_from_query_result(
    query_result: dict[str, Any] | None,
    *,
    title: str | None = None,
    question: str | None = None,
) -> list[dict[str, Any]]:
    """Build bar/line/pie/table chart specs from explorer output."""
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
            return stamp_chart_ids([chart])
        return []

    if kind == "series":
        rows = [
            {"category": str(item.get("index")), "value": item.get("value")}
            for item in (payload.get("rows") or [])
            if isinstance(item, dict)
        ]
        rows = [r for r in rows if is_number(r.get("value"))][:50]
        if len(rows) < 2:
            return []
        chart_type = decide_chart_type(
            question=question,
            x_key="category",
            y_keys=["value"],
            rows=rows,
        ).type
        return stamp_chart_ids(
            [
                with_pie_keys(
                    {
                        "type": chart_type,
                        "title": title or "Comparison",
                        "x_key": "category",
                        "y_keys": ["value"],
                        "data": rows,
                    },
                    name_key="category",
                    value_key="value",
                )
            ]
        )

    if kind == "dataframe":
        return stamp_chart_ids(
            _charts_from_tabular(
                columns=[str(c) for c in (payload.get("columns") or [])],
                raw_rows=[
                    row
                    for row in (payload.get("rows") or [])
                    if isinstance(row, dict)
                ][:50],
                title=title,
                question=question,
                allow_table_fallback=True,
            )
        )

    if kind == "list":
        rows = [
            item for item in (payload.get("rows") or []) if isinstance(item, dict)
        ]
        if len(rows) < 2:
            return []
        return stamp_chart_ids(
            _charts_from_tabular(
                columns=list(rows[0].keys()),
                raw_rows=rows[:50],
                title=title,
                question=question,
                allow_table_fallback=False,
            )
        )

    return []


def _charts_from_tabular(
    *,
    columns: list[str],
    raw_rows: list[dict[str, Any]],
    title: str | None,
    question: str | None,
    allow_table_fallback: bool,
) -> list[dict[str, Any]]:
    if len(raw_rows) < 2 or not columns:
        return []
    x_key = pick_category_key(columns, raw_rows) or columns[0]
    y_keys = [
        c for c in columns if c != x_key and column_mostly_numeric(raw_rows, c)
    ]
    if not y_keys:
        if not allow_table_fallback:
            return []
        return [
            {
                "type": "table",
                "title": title or "Results",
                "x_key": x_key,
                "y_keys": [c for c in columns if c != x_key],
                "data": raw_rows[:10],
            }
        ]
    chart_type = decide_chart_type(
        question=question,
        x_key=x_key,
        y_keys=y_keys[:3],
        rows=raw_rows,
    ).type
    return [
        with_pie_keys(
            {
                "type": chart_type,
                "title": title or "Comparison",
                "x_key": x_key,
                "y_keys": y_keys[:3],
                "data": raw_rows,
            },
            name_key=x_key,
            value_key=y_keys[0],
        )
    ]
