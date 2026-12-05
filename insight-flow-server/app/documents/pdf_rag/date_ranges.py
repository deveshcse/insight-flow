"""General-purpose deterministic date-range duration calculator (stdlib only)."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from datetime import date
from typing import Any

_PRESENT_TOKENS = frozenset(
    {"present", "current", "ongoing", "till date", "to date", "now", "today"}
)
_DAYS_PER_MONTH = 30.4375

_MONTH_NAMES: dict[str, int] = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_ISO_MONTH_RE = re.compile(r"^(\d{4})-(\d{1,2})$")
_SLASH_MONTH_RE = re.compile(r"^(\d{1,2})/(\d{4})$")
_MONTH_YEAR_RE = re.compile(r"^([A-Za-z]+)\.?\s*,?\s*(\d{4})$")
_YEAR_ONLY_RE = re.compile(r"^(\d{4})$")


def _next_month_start(year: int, month: int) -> date:
    if month == 12:
        return date(year + 1, 1, 1)
    return date(year, month + 1, 1)


def is_present_marker(value: str | None) -> bool:
    if value is None:
        return True
    cleaned = " ".join(str(value).strip().lower().split())
    return not cleaned or cleaned in _PRESENT_TOKENS


def parse_range_date(raw: str | None, *, is_end: bool, today: date) -> date:
    """Parse a date string into a half-open interval boundary date."""
    if is_end and is_present_marker(raw):
        return today
    text = (raw or "").strip()
    if not text:
        raise ValueError("Missing start date for range entry.")

    if match := _ISO_DATE_RE.match(text):
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))

    if match := _ISO_MONTH_RE.match(text):
        year, month = int(match.group(1)), int(match.group(2))
        return _next_month_start(year, month) if is_end else date(year, month, 1)

    if match := _SLASH_MONTH_RE.match(text):
        month, year = int(match.group(1)), int(match.group(2))
        return _next_month_start(year, month) if is_end else date(year, month, 1)

    if match := _MONTH_YEAR_RE.match(text):
        month_key = match.group(1).lower()
        year = int(match.group(2))
        if month_key in _MONTH_NAMES:
            month = _MONTH_NAMES[month_key]
            return _next_month_start(year, month) if is_end else date(year, month, 1)

    if match := _YEAR_ONLY_RE.match(text):
        year = int(match.group(1))
        return date(year + 1, 1, 1) if is_end else date(year, 1, 1)

    raise ValueError(f"Unrecognized date format: {raw!r}")


def _interval_months(start: date, end: date) -> float:
    if end <= start:
        return 0.0
    months = (end.year - start.year) * 12 + (end.month - start.month)
    return max(0.0, months + (end.day - start.day) / _DAYS_PER_MONTH)


def _merge_intervals(intervals: Sequence[tuple[date, date]]) -> list[tuple[date, date]]:
    valid = sorted((s, e) for s, e in intervals if e > s)
    if not valid:
        return []
    merged: list[tuple[date, date]] = [valid[0]]
    for start, end in valid[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def _sum_merged_months(intervals: Sequence[tuple[date, date]]) -> float:
    return round(sum(_interval_months(s, e) for s, e in _merge_intervals(intervals)), 1)


def calculate_date_ranges(
    ranges: Sequence[dict[str, Any]],
    *,
    exclude_categories: Sequence[str] | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Compute per-item durations, merged total, per-category totals, and optional filtered total."""
    ref_today = today or date.today()
    excluded = {str(c).strip().lower() for c in (exclude_categories or []) if str(c).strip()}

    items: list[dict[str, Any]] = []
    all_intervals: list[tuple[date, date]] = []
    by_category_intervals: dict[str, list[tuple[date, date]]] = defaultdict(list)
    filtered_intervals: list[tuple[date, date]] = []

    for entry in ranges:
        label = str(entry.get("label") or "").strip()
        start_raw = str(entry.get("start") or "").strip()
        end_raw = entry.get("end_or_present")
        category = str(entry.get("category") or "").strip()

        start_dt = parse_range_date(start_raw, is_end=False, today=ref_today)
        end_dt = parse_range_date(
            None if end_raw is None else str(end_raw),
            is_end=True,
            today=ref_today,
        )
        months = round(_interval_months(start_dt, end_dt), 1)
        days = max(0, (end_dt - start_dt).days)

        all_intervals.append((start_dt, end_dt))
        if category:
            by_category_intervals[category].append((start_dt, end_dt))
        if category.lower() not in excluded:
            filtered_intervals.append((start_dt, end_dt))

        end_display = (
            "Present"
            if is_present_marker(None if end_raw is None else str(end_raw))
            else str(end_raw).strip()
        )
        items.append(
            {
                "label": label,
                "start": start_raw,
                "end_or_present": end_display,
                "category": category or None,
                "months": months,
                "days": days,
            }
        )

    total_months = _sum_merged_months(all_intervals)
    by_category = {
        cat: {"months": (m := _sum_merged_months(ivs)), "years": round(m / 12.0, 2)}
        for cat, ivs in by_category_intervals.items()
    }
    result: dict[str, Any] = {
        "as_of": ref_today.isoformat(),
        "items": items,
        "total_months": total_months,
        "total_years": round(total_months / 12.0, 2),
        "by_category": by_category,
    }
    if excluded:
        filtered_months = _sum_merged_months(filtered_intervals)
        result["excluded_categories"] = sorted(excluded)
        result["total_months_excluding"] = filtered_months
        result["total_years_excluding"] = round(filtered_months / 12.0, 2)
    return result
