"""LLM assigns semantic Tailwind chart color tokens onto chart specs."""

from __future__ import annotations

import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agents.chart_type_decision import SUPPORTED_CHART_TYPES
from app.llm.provider import get_chat_model

logger = logging.getLogger(__name__)

CHART_COLOR_TOKENS = frozenset(
    {
        "positive",
        "negative",
        "warning",
        "info",
        "chart-1",
        "chart-2",
        "chart-3",
        "chart-4",
        "chart-5",
    }
)

CHART_COLOR_SYSTEM = """
You assign semantic chart color tokens for a data analytics UI.

Allowed token ids ONLY (never hex, rgb, or CSS/Tailwind class names):
- positive — growth, gain, success, yes, increase
- negative — loss, risk, fail, no, decrease
- warning — caution, pending, anomaly
- info — neutral primary metric
- chart-1 … chart-5 — distinct unrelated categories/series

Rules:
- Keys in series_colors must match series names (y_keys) or pie slice labels.
- For type "waterfall", keys MUST be exactly: increase, decrease, total
  (map to positive / negative / info unless the question implies otherwise).
- Prefer valence tokens when meaning is clear; else chart-1…chart-5.
- Reuse the same token for the same series name across charts in one response.
- Skip type "table". Omit keys you cannot color confidently.
""".strip()


class ChartColorAssignment(BaseModel):
    chart_id: str | None = Field(
        default=None, description="Chart id when present"
    )
    chart_index: int = Field(description="0-based index in the charts list")
    series_colors: dict[str, str] = Field(
        default_factory=dict,
        description="series or category name → allowlisted token id",
    )


class ChartColorsPayload(BaseModel):
    assignments: list[ChartColorAssignment] = Field(default_factory=list)


def sanitize_series_colors(raw: dict[str, Any] | None) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    cleaned: dict[str, str] = {}
    for key, value in raw.items():
        name = str(key or "").strip()
        token = str(value or "").strip().lower()
        if not name or token not in CHART_COLOR_TOKENS:
            continue
        cleaned[name] = token
    return cleaned


def _series_keys_for_chart(chart: dict[str, Any]) -> list[str]:
    chart_type = str(chart.get("type") or "")
    if chart_type == "table":
        return []
    y_keys = [str(k) for k in (chart.get("y_keys") or []) if k]
    # Waterfall renderer keys colors by role, not category labels.
    if chart_type == "waterfall":
        return ["increase", "decrease", "total"]
    if chart_type == "pie":
        name_key = chart.get("name_key") or chart.get("x_key")
        rows = chart.get("data") or []
        labels: list[str] = []
        if isinstance(rows, list) and name_key:
            for row in rows:
                if not isinstance(row, dict):
                    continue
                label = str(row.get(name_key) or "").strip()
                if label and label not in labels:
                    labels.append(label)
        return labels or y_keys
    return y_keys


def assign_chart_colors(
    charts: list[dict[str, Any]],
    *,
    question: str = "",
) -> list[dict[str, Any]]:
    """Attach series_colors via LLM; on failure leave charts unchanged."""
    if not charts:
        return charts

    colorable = [
        (index, chart)
        for index, chart in enumerate(charts)
        if isinstance(chart, dict)
        and str(chart.get("type") or "") in SUPPORTED_CHART_TYPES
        and str(chart.get("type") or "") != "table"
        and _series_keys_for_chart(chart)
    ]
    if not colorable:
        return charts

    slim = []
    for index, chart in colorable:
        slim.append(
            {
                "chart_index": index,
                "chart_id": chart.get("id"),
                "type": chart.get("type"),
                "title": chart.get("title"),
                "series_or_categories": _series_keys_for_chart(chart),
            }
        )

    try:
        llm = get_chat_model(temperature=0)
        structured = llm.with_structured_output(ChartColorsPayload)
        payload: ChartColorsPayload = structured.invoke(
            [
                SystemMessage(content=CHART_COLOR_SYSTEM),
                HumanMessage(
                    content=json.dumps(
                        {"question": question, "charts": slim},
                        default=str,
                    )
                ),
            ]
        )
    except Exception:  # noqa: BLE001
        logger.exception("assign_chart_colors failed")
        return charts

    by_index: dict[int, dict[str, str]] = {}
    for item in payload.assignments:
        colors = sanitize_series_colors(item.series_colors)
        if colors:
            by_index[int(item.chart_index)] = colors

    updated: list[dict[str, Any]] = []
    for index, chart in enumerate(charts):
        if not isinstance(chart, dict):
            continue
        colors = by_index.get(index)
        if colors:
            updated.append({**chart, "series_colors": colors})
        else:
            existing = sanitize_series_colors(chart.get("series_colors"))
            if existing:
                updated.append({**chart, "series_colors": existing})
            else:
                updated.append(chart)
    return updated
