"""Deterministic chart type selection (pie for small categorical totals)."""

from __future__ import annotations

from app.agents.chart_rules import charts_from_query_result


def test_gender_totals_prefer_pie() -> None:
    query_result = {
        "result": {
            "type": "dataframe",
            "columns": ["Gender", "Total Amount"],
            "rows": [
                {"Gender": "Male", "Total Amount": 232540},
                {"Gender": "Female", "Total Amount": 221660},
            ],
        }
    }
    charts = charts_from_query_result(
        query_result,
        title="Total sales by Gender",
        question="What is the total sales amount for each Gender?",
    )
    assert len(charts) == 1
    chart = charts[0]
    assert chart["type"] == "pie"
    assert chart["name_key"] == "Gender"
    assert chart["value_key"] == "Total Amount"
    assert isinstance(chart.get("id"), str) and chart["id"]


def test_many_categories_stay_bar() -> None:
    rows = [{"cat": f"c{i}", "value": i * 10} for i in range(8)]
    query_result = {
        "result": {
            "type": "dataframe",
            "columns": ["cat", "value"],
            "rows": rows,
        }
    }
    charts = charts_from_query_result(
        query_result,
        question="Sales for each category",
    )
    assert charts[0]["type"] == "bar"


def test_temporal_prefers_line() -> None:
    query_result = {
        "result": {
            "type": "dataframe",
            "columns": ["month", "sales"],
            "rows": [
                {"month": "2024-01", "sales": 10},
                {"month": "2024-02", "sales": 20},
                {"month": "2024-03", "sales": 15},
            ],
        }
    }
    charts = charts_from_query_result(query_result, question="Sales over time")
    assert charts[0]["type"] == "line"
