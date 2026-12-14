import pytest

from app.data_sources.sql_charts import chart_from_sql_rows


@pytest.fixture(autouse=True)
def _skip_llm_chart_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.agents.chart_colors.assign_chart_colors",
        lambda charts, question="": charts,
    )


def test_trend_question_with_month_becomes_line() -> None:
    rows = [
        {"month": "2024-01-01", "total_revenue": 100.0},
        {"month": "2024-02-01", "total_revenue": 200.0},
        {"month": "2024-03-01", "total_revenue": 150.0},
    ]
    chart = chart_from_sql_rows(
        title="Revenue",
        question="What is the monthly revenue trend?",
        columns=["month", "total_revenue"],
        rows=rows,
    )
    assert chart["type"] == "line"
    assert chart["x_key"] == "month"
    assert chart["y_keys"] == ["total_revenue"]


def test_segment_breakdown_pivots_to_multi_series() -> None:
    rows = [
        {"month": "2024-01-01", "segment": "enterprise", "total_revenue": 100.0},
        {"month": "2024-01-01", "segment": "smb", "total_revenue": 40.0},
        {"month": "2024-02-01", "segment": "enterprise", "total_revenue": 120.0},
        {"month": "2024-02-01", "segment": "smb", "total_revenue": 50.0},
    ]
    chart = chart_from_sql_rows(
        title="Revenue by segment",
        question="Monthly revenue trend by customer segment",
        columns=["month", "segment", "total_revenue"],
        rows=rows,
    )
    assert chart["type"] == "line"
    assert chart["x_key"] == "month"
    assert set(chart["y_keys"]) == {"enterprise", "smb"}


def test_few_categories_with_breakdown_hint_prefer_pie() -> None:
    rows = [
        {"priority": "medium", "open_ticket_count": 2},
        {"priority": "high", "open_ticket_count": 1},
    ]
    chart = chart_from_sql_rows(
        title="Tickets",
        question="Open tickets grouped by priority",
        columns=["priority", "open_ticket_count"],
        rows=rows,
    )
    assert chart["type"] in {"pie", "bar"}
    assert chart["x_key"] == "priority"


def test_interval_strings_become_hours_bar() -> None:
    rows = [
        {"channel": "email", "average_resolution_time": "2 days, 9:10:00"},
        {"channel": "phone", "average_resolution_time": "20:00:00"},
        {"channel": "chat", "average_resolution_time": "0:40:00"},
        {"channel": "portal", "average_resolution_time": "1:20:00"},
    ]
    chart = chart_from_sql_rows(
        title="Resolution by channel",
        question="Average resolution time by support channel",
        columns=["channel", "average_resolution_time"],
        rows=rows,
    )
    assert chart["type"] in {"bar", "pie"}
    assert chart["x_key"] == "channel"
    assert chart["y_keys"] == ["average_resolution_time_hours"]
    chat = next(r for r in chart["data"] if r["channel"] == "chat")
    assert chat["average_resolution_time_hours"] == round(40 / 60, 4)
