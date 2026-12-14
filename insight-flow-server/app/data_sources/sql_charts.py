"""Build frontend chart specs from SQL query rows for scheduled reports."""

from __future__ import annotations

from typing import Any

from app.agents.chart_rules import stamp_chart_ids
from app.agents.chart_rules_util import (
    column_mostly_numeric,
    looks_temporal,
    pick_category_key,
    with_pie_keys,
)
from app.agents.chart_type_decision import decide_chart_type
from app.data_sources.sql_chart_durations import normalize_duration_columns


def chart_from_sql_rows(
    *,
    title: str,
    question: str,
    columns: list[str],
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Prefer bar/line/pie; fall back to a table chart."""
    data = [row for row in rows if isinstance(row, dict)][:50]
    cols = [str(c) for c in columns] or (
        list(data[0].keys()) if data else []
    )
    cols, data = normalize_duration_columns(cols, data)
    if len(data) < 2 or not cols:
        return _table_chart(title=title, rows=data)

    pivoted = _pivot_if_needed(columns=cols, rows=data)
    if pivoted is not None:
        cols, data = pivoted

    x_key = pick_category_key(cols, data) or cols[0]
    y_keys = [
        col
        for col in cols
        if col != x_key and column_mostly_numeric(data, col)
    ][:4]
    if not y_keys:
        return _table_chart(title=title, rows=data)

    from app.agents.chart_colors import assign_chart_colors

    chart_type = decide_chart_type(
        question=question, x_key=x_key, y_keys=y_keys, rows=data
    ).type
    charts = stamp_chart_ids(
        [
            with_pie_keys(
                {
                    "type": chart_type,
                    "title": title or "Results",
                    "x_key": x_key,
                    "y_keys": y_keys,
                    "data": data,
                },
                name_key=x_key,
                value_key=y_keys[0],
            )
        ]
    )
    return assign_chart_colors(charts, question=question)[0]


def _table_chart(*, title: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    return stamp_chart_ids(
        [{"type": "table", "title": title, "data": rows[:50]}]
    )[0]


def _pivot_if_needed(
    *, columns: list[str], rows: list[dict[str, Any]]
) -> tuple[list[str], list[dict[str, Any]]] | None:
    """Wide-pivot 2 categorical + 1 numeric (e.g. month × segment → revenue)."""
    cats = [c for c in columns if not column_mostly_numeric(rows, c)]
    nums = [c for c in columns if column_mostly_numeric(rows, c)]
    if len(cats) != 2 or len(nums) != 1 or len(rows) < 2:
        return None

    x_key, series_key = cats[0], cats[1]
    if looks_temporal(series_key, rows) and not looks_temporal(x_key, rows):
        x_key, series_key = series_key, x_key
    value_key = nums[0]

    series_names: list[str] = []
    for row in rows:
        name = str(row.get(series_key) or "").strip() or "value"
        if name not in series_names:
            series_names.append(name)
    if not (1 < len(series_names) <= 8):
        return None

    by_x: dict[str, dict[str, Any]] = {}
    for row in rows:
        x_val = str(row.get(x_key) or "")
        series = str(row.get(series_key) or "").strip() or "value"
        entry = by_x.setdefault(x_val, {x_key: row.get(x_key)})
        entry[series] = row.get(value_key)

    wide_rows = list(by_x.values())
    if len(wide_rows) < 2:
        return None
    return [x_key, *series_names], wide_rows
