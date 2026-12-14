"""Situation → chart type decision matrix."""

from __future__ import annotations

from app.agents.chart_type_decision import decide_chart_type


def test_honors_explicit_type() -> None:
    decision = decide_chart_type(
        question="Sales by region",
        x_key="region",
        y_keys=["sales"],
        rows=[{"region": "A", "sales": 1}, {"region": "B", "sales": 2}],
        requested_type="waterfall",
    )
    assert decision.type == "waterfall"


def test_grouped_bar_alias() -> None:
    decision = decide_chart_type(
        question="x",
        x_key="cat",
        y_keys=["a", "b"],
        rows=[{"cat": "A", "a": 1, "b": 2}],
        requested_type="grouped_bar",
    )
    assert decision.type == "bar"


def test_waterfall_language() -> None:
    rows = [
        {"step": "Start", "delta": 100},
        {"step": "Cost", "delta": -20},
        {"step": "End", "delta": 80, "is_total": True},
    ]
    decision = decide_chart_type(
        question="Show a P&L bridge from start to end",
        x_key="step",
        y_keys=["delta"],
        rows=rows,
    )
    assert decision.type == "waterfall"


def test_histogram_language() -> None:
    decision = decide_chart_type(
        question="Show the distribution of ages",
        x_key="bin",
        y_keys=["count"],
        rows=[{"bin": "0-10", "count": 3}, {"bin": "10-20", "count": 5}],
    )
    assert decision.type == "histogram"


def test_scatter_two_numeric() -> None:
    rows = [
        {"height": 150, "weight": 50},
        {"height": 160, "weight": 55},
        {"height": 170, "weight": 65},
    ]
    decision = decide_chart_type(
        question="Relationship between height and weight",
        x_key="height",
        y_keys=["weight"],
        rows=rows,
    )
    assert decision.type == "scatter"


def test_temporal_line_vs_area() -> None:
    rows = [
        {"month": "2024-01", "sales": 10},
        {"month": "2024-02", "sales": 20},
    ]
    line = decide_chart_type(
        question="Sales over time",
        x_key="month",
        y_keys=["sales"],
        rows=rows,
    )
    area = decide_chart_type(
        question="Cumulative sales area chart over time",
        x_key="month",
        y_keys=["sales"],
        rows=rows,
    )
    assert line.type == "line"
    assert area.type == "area"


def test_stacked_bar_composition() -> None:
    rows = [
        {"region": "East", "a": 1, "b": 2},
        {"region": "West", "a": 3, "b": 4},
    ]
    decision = decide_chart_type(
        question="Stacked composition of a and b by region",
        x_key="region",
        y_keys=["a", "b"],
        rows=rows,
    )
    assert decision.type == "stacked_bar"


def test_ranking_horizontal_bar() -> None:
    rows = [{"name": "Product Alpha Long", "sales": 10 + i} for i in range(5)]
    decision = decide_chart_type(
        question="Top 5 products by sales ranking",
        x_key="name",
        y_keys=["sales"],
        rows=rows,
    )
    assert decision.type == "horizontal_bar"


def test_default_bar() -> None:
    rows = [{"cat": f"c{i}", "value": i} for i in range(8)]
    decision = decide_chart_type(
        question="Sales for each category",
        x_key="cat",
        y_keys=["value"],
        rows=rows,
    )
    assert decision.type == "bar"


def test_from_to_range_is_not_waterfall() -> None:
    rows = [
        {"month": "Jan", "sales": 10},
        {"month": "Feb", "sales": 12},
        {"month": "Mar", "sales": 9},
    ]
    decision = decide_chart_type(
        question="Sales from Jan to Mar",
        x_key="month",
        y_keys=["sales"],
        rows=rows,
    )
    assert decision.type != "waterfall"


def test_combine_word_is_not_histogram() -> None:
    rows = [{"cat": "A", "value": 1}, {"cat": "B", "value": 2}]
    decision = decide_chart_type(
        question="Combine revenue by category",
        x_key="cat",
        y_keys=["value"],
        rows=rows,
    )
    assert decision.type != "histogram"


def test_distribution_by_category_is_not_histogram() -> None:
    rows = [{"region": "East", "revenue": 10}, {"region": "West", "revenue": 12}]
    decision = decide_chart_type(
        question="Distribution of revenue by region",
        x_key="region",
        y_keys=["revenue"],
        rows=rows,
    )
    assert decision.type != "histogram"


def test_numeric_year_without_scatter_language_is_line() -> None:
    rows = [{"year": 2022, "sales": 10}, {"year": 2023, "sales": 12}, {"year": 2024, "sales": 11}]
    decision = decide_chart_type(
        question="Sales by year",
        x_key="year",
        y_keys=["sales"],
        rows=rows,
    )
    assert decision.type == "line"


def test_two_numeric_without_scatter_language_is_bar() -> None:
    rows = [{"height": 140 + i, "weight": 40 + i} for i in range(8)]
    decision = decide_chart_type(
        question="Height and weight sample",
        x_key="height",
        y_keys=["weight"],
        rows=rows,
    )
    assert decision.type == "bar"
