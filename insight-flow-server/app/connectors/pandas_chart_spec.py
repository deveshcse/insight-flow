"""Sandbox helpers: chart_spec + decide_chart_type for pandas explorer."""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.agents.chart_type_decision import decide_chart_type
from app.connectors.jsonable import to_jsonable


class PandasChartSpecError(Exception):
    """Raised when sandbox chart helpers get invalid input."""


def chart_spec(
    kind: str,
    title: str,
    wide: Any,
    x_label: str = "",
    y_label: str = "",
    unit: str = "",
    notes: list[str] | None = None,
    question: str = "",
) -> dict[str, Any]:
    """Build a frontend chart dict from a wide DataFrame (index = x, cols = series).

    Use kind=\"auto\" (or omit) to let decide_chart_type pick from the situation.
    """
    frame = wide
    if isinstance(frame, pd.Series):
        frame = frame.to_frame(name=str(frame.name or "value"))
    if not isinstance(frame, pd.DataFrame):
        raise PandasChartSpecError("chart_spec expects a DataFrame or Series")

    reset = frame.reset_index()
    x_key = str(reset.columns[0])
    y_keys = [str(c) for c in reset.columns[1:]]
    rows = reset.where(pd.notnull(reset), None).to_dict(orient="records")
    data = [{str(k): to_jsonable(v) for k, v in row.items()} for row in rows][:50]

    chart_type = decide_chart_type(
        question=question or title,
        x_key=x_key,
        y_keys=y_keys,
        rows=data,
        requested_type=kind,
    ).type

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


def decide_chart_type_tool(
    *,
    question: str = "",
    x_key: str = "",
    y_keys: list[str] | None = None,
    rows: list[dict[str, Any]] | None = None,
    wide: Any = None,
    requested_type: str | None = None,
) -> dict[str, str]:
    """Sandbox helper: situation → chart type (+ reason)."""
    resolved_x = x_key
    resolved_y = list(y_keys or [])
    resolved_rows = list(rows or [])
    if wide is not None and not resolved_rows:
        frame = wide
        if isinstance(frame, pd.Series):
            frame = frame.to_frame(name=str(frame.name or "value"))
        if not isinstance(frame, pd.DataFrame):
            raise PandasChartSpecError(
                "decide_chart_type expects rows or a DataFrame"
            )
        reset = frame.reset_index()
        resolved_x = str(reset.columns[0])
        resolved_y = [str(c) for c in reset.columns[1:]]
        raw = reset.where(pd.notnull(reset), None).to_dict(orient="records")
        resolved_rows = [
            {str(k): to_jsonable(v) for k, v in row.items()} for row in raw
        ][:50]

    decision = decide_chart_type(
        question=question,
        x_key=resolved_x,
        y_keys=resolved_y,
        rows=resolved_rows,
        requested_type=requested_type,
    )
    return {"type": decision.type, "reason": decision.reason}
