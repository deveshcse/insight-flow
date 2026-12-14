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
    r"\bwaterfall\b|\bbridge\b|\bcontribution\s+walk\b|"
    r"\bp\s*&\s*l\b|\bpnl\b|\bwalk(?:down|through)\b|\breconciliation\b|"
    r"\bincrease(?:s|d)?\s+and\s+decrease|\bstep\s*change\b",
    re.I,
)
HISTOGRAM_HINT = re.compile(
    r"\bhistogram\b|\bbinned\b|\bbins\b|\bfrequency\s+dist(?:ribution)?\b|"
    r"\bdistribution of\b(?!.+\bby\b)",
    re.I,
)
SCATTER_HINT = re.compile(
    r"\bscatter\b|\bcorrelation\b|\brelationship between\b|"
    r"\bvs\.?\s+\w+\s+plot\b",
    re.I,
)
AREA_HINT = re.compile(
    r"\bcumulative\b|\bstacked\s+area\b|\bfilled\s+area\b|"
    r"\bshare\s+over\s+time\b|\barea\s+chart\b",
    re.I,
)
STACKED_HINT = re.compile(
    r"\bstack(?:ed)?\b|\bcomposition\b|\bshare\s+by\b|"
    r"\bbreakdown\s+by\s+series\b|\bpart(?:s)?\s+of\s+each\b",
    re.I,
)
RANK_HINT = re.compile(
    r"\brank(?:ing)?\b|\btop\s+\d+\b|\bbottom\s+\d+\b|"
    r"\bhighest\b|\blowest\b|\bleaderboard\b|\bsorted\s+by\b",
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

    # Temporal before scatter so year/month numeric axes stay line/area.
    if looks_temporal(x_key, rows):
        if AREA_HINT.search(blob):
            return ChartTypeDecision("area", "temporal_area_hint")
        return ChartTypeDecision("line", "temporal_x")

    if _wants_scatter(blob, x_key, y_keys, rows):
        return ChartTypeDecision("scatter", "scatter_language_numeric")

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
    """Scatter only with explicit language AND two numeric axes."""
    if not SCATTER_HINT.search(question):
        return False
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
