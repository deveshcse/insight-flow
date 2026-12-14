"""Sanitize LLM chart color tokens."""

from __future__ import annotations

from app.agents.chart_colors import sanitize_series_colors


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
