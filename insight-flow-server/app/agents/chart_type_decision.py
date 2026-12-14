"""Situation → chart type decision tool (single source of truth)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.agents.chart_rules_util import (
    column_mostly_numeric,
    looks_temporal,
    wants_pie,
)

SUPPORTED_CHART_TYPES = frozenset(
    {
        "bar",
        "horizontal_bar",
        "stacked_bar",
        "line",
        "area",
        "pie",
        "scatter",
        "histogram",
        "waterfall",
        "table",
    }
)

TYPE_ALIASES = {
    "grouped_bar": "bar",
    "column": "bar",
    "donut": "pie",
}

WATERFALL_HINT = re.compile(
    r"waterfall|bridge|contribution|p\s*&\s*l|pnl|"
    r"from\s+.+\s+to\s+|walk(?:down|through)|reconciliation|"
    r"increase(?:s|d)?\s+and\s+decrease|step\s*change",
    re.I,
)
HISTOGRAM_HINT = re.compile(
    r"histogram|distribution\s+of|bin(?:ned|s)?|frequency\s+dist",
    re.I,
)
SCATTER_HINT = re.compile(
    r"scatter|correlation|relationship\s+between|vs\.?\s+\w+\s+plot",
    re.I,
)
AREA_HINT = re.compile(
    r"cumulative|stacked\s+area|filled\s+area|share\s+over\s+time|"
    r"area\s+chart",
    re.I,
)
STACKED_HINT = re.compile(
    r"stack(?:ed)?|composition|share\s+by|breakdown\s+by\s+series|"
    r"part(?:s)?\s+of\s+each",
    re.I,
)
RANK_HINT = re.compile(
    r"\brank(?:ing)?\b|\btop\s+\d+\b|\bbottom\s+\d+\b|"
    r"highest|lowest|leaderboard|sorted\s+by",
    re.I,
)


@dataclass(frozen=True)
class ChartTypeDecision:
    type: str
    reason: str


def normalize_requested_type(requested_type: str | None) -> str | None:
    if not requested_type:
        return None
    raw = str(requested_type).strip().lower()
    if not raw or raw in {"auto", "default"}:
        return None
    aliased = TYPE_ALIASES.get(raw, raw)
    if aliased in SUPPORTED_CHART_TYPES:
        return aliased
    return None


def decide_chart_type(
    *,
    question: str | None,
    x_key: str,
    y_keys: list[str],
    rows: list[dict[str, Any]],
    requested_type: str | None = None,
) -> ChartTypeDecision:
    """Pick chart type from explicit request or priority situation rules."""
    honored = normalize_requested_type(requested_type)
    if honored:
        return ChartTypeDecision(honored, f"explicit_type:{honored}")

    blob = (question or "").strip()
    n = len(rows)
    y_keys = [str(k) for k in y_keys if k]
    x_key = str(x_key or "")

    if not y_keys or n < 1:
        return ChartTypeDecision("table", "no_numeric_series")

    if WATERFALL_HINT.search(blob):
        return ChartTypeDecision("waterfall", "waterfall_language")

    if HISTOGRAM_HINT.search(blob):
        return ChartTypeDecision("histogram", "histogram_language")

    if _wants_scatter(blob, x_key, y_keys, rows):
        return ChartTypeDecision("scatter", "scatter_or_two_numeric")

    if looks_temporal(x_key, rows):
        if AREA_HINT.search(blob):
            return ChartTypeDecision("area", "temporal_area_hint")
        return ChartTypeDecision("line", "temporal_x")

    # Ranking before pie: "top N by X" must not become pie via broad "by …" hints.
    if RANK_HINT.search(blob) or _long_category_labels(x_key, rows):
        return ChartTypeDecision("horizontal_bar", "ranking_or_long_labels")

    if len(y_keys) == 1 and 2 <= n <= 6 and wants_pie(blob, x_key, n):
        return ChartTypeDecision("pie", "part_to_whole")

    if 2 <= len(y_keys) <= 4 and STACKED_HINT.search(blob):
        return ChartTypeDecision("stacked_bar", "stacked_composition")

    return ChartTypeDecision("bar", "default_category_compare")


def _wants_scatter(
    question: str,
    x_key: str,
    y_keys: list[str],
    rows: list[dict[str, Any]],
) -> bool:
    if SCATTER_HINT.search(question):
        return True
    if len(y_keys) < 1 or len(rows) < 3:
        return False
    if not column_mostly_numeric(rows, x_key):
        return False
    return column_mostly_numeric(rows, y_keys[0])


def _long_category_labels(x_key: str, rows: list[dict[str, Any]]) -> bool:
    if not rows:
        return False
    sample = [str(row.get(x_key) or "") for row in rows[:12]]
    if not sample:
        return False
    avg_len = sum(len(s) for s in sample) / len(sample)
    return avg_len >= 14
