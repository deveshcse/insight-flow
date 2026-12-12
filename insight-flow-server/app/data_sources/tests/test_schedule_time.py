from datetime import UTC, datetime

from app.data_sources.schedule_time import compute_next_run_at


def test_daily_next_run_same_day_when_before_time():
    after = datetime(2026, 4, 12, 8, 0, tzinfo=UTC)
    nxt = compute_next_run_at(frequency="daily", time_utc="09:00", after=after)
    assert nxt == datetime(2026, 4, 12, 9, 0, tzinfo=UTC)


def test_daily_next_run_rolls_forward():
    after = datetime(2026, 4, 12, 10, 0, tzinfo=UTC)
    nxt = compute_next_run_at(frequency="daily", time_utc="09:00", after=after)
    assert nxt == datetime(2026, 4, 13, 9, 0, tzinfo=UTC)


def test_weekly_next_run():
    # 2026-04-12 is Sunday (weekday 6)
    after = datetime(2026, 4, 12, 10, 0, tzinfo=UTC)
    nxt = compute_next_run_at(
        frequency="weekly", time_utc="09:00", weekday=0, after=after
    )
    assert nxt.weekday() == 0
    assert nxt.hour == 9


def test_validate_readonly_sql_rejects_delete():
    from app.connectors.postgres_connector import (
        PostgresConnectorError,
        validate_readonly_sql,
    )
    import pytest

    with pytest.raises(PostgresConnectorError):
        validate_readonly_sql("DELETE FROM users")
