"""Sanitize LLM chart color tokens."""

from __future__ import annotations

from app.agents.chart_colors import _series_keys_for_chart, sanitize_series_colors


def test_waterfall_color_keys_are_roles() -> None:
    keys = _series_keys_for_chart(
        {
            "type": "waterfall",
            "x_key": "step",
            "y_keys": ["delta"],
            "data": [{"step": "A", "delta": 1}],
        }
    )
    assert keys == ["increase", "decrease", "total"]


def test_sanitize_keeps_allowlisted_tokens() -> None:
    cleaned = sanitize_series_colors(
        {
            "Revenue": "positive",
            "Loss": "negative",
            "Other": "chart-3",
            "Bad": "bg-red-500",
            "Hex": "#ff0000",
            "": "info",
        }
    )
    assert cleaned == {
        "Revenue": "positive",
        "Loss": "negative",
        "Other": "chart-3",
    }


def test_sanitize_empty() -> None:
    assert sanitize_series_colors(None) == {}
    assert sanitize_series_colors("nope") == {}  # type: ignore[arg-type]
