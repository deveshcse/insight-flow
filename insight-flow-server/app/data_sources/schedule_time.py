"""Compute next UTC run times for daily / weekly / monthly schedules."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


def _parse_hhmm(time_utc: str) -> tuple[int, int]:
    hour_s, minute_s = time_utc.split(":", 1)
    return int(hour_s), int(minute_s)


def compute_next_run_at(
    *,
    frequency: str,
    time_utc: str,
    weekday: int | None = None,
    day_of_month: int | None = None,
    after: datetime | None = None,
) -> datetime:
    """Return the next run strictly after `after` (default: now UTC)."""
    base = after or datetime.now(UTC)
    if base.tzinfo is None:
        base = base.replace(tzinfo=UTC)
    else:
        base = base.astimezone(UTC)
    hour, minute = _parse_hhmm(time_utc)

    if frequency == "daily":
        candidate = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if candidate <= base:
            candidate = candidate + timedelta(days=1)
        return candidate

    if frequency == "weekly":
        if weekday is None:
            raise ValueError("weekday is required for weekly schedules")
        candidate = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
        days_ahead = (weekday - candidate.weekday()) % 7
        candidate = candidate + timedelta(days=days_ahead)
        if candidate <= base:
            candidate = candidate + timedelta(days=7)
        return candidate

    if frequency == "monthly":
        if day_of_month is None:
            raise ValueError("day_of_month is required for monthly schedules")
        year, month = base.year, base.month
        for _ in range(28):
            try:
                candidate = datetime(
                    year, month, day_of_month, hour, minute, tzinfo=UTC
                )
            except ValueError:
                month += 1
                if month > 12:
                    month = 1
                    year += 1
                continue
            if candidate > base:
                return candidate
            month += 1
            if month > 12:
                month = 1
                year += 1
        raise ValueError("Could not compute next monthly run")

    raise ValueError(f"Unsupported frequency: {frequency}")
