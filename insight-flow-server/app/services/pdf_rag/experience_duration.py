"""Deterministic work-experience duration calculator (stdlib only)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date
from typing import Any

_PRESENT_TOKENS = frozenset(
    {"present", "current", "ongoing", "till date", "to date", "now", "today"}
)
_INTERNSHIP_TOKENS = ("intern", "trainee", "co-op", "coop")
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


def is_internship_type(role_type: str | None, role_title: str | None = None) -> bool:
    combined = f"{role_type or ''} {role_title or ''}".lower()
    return any(token in combined for token in _INTERNSHIP_TOKENS)


def parse_experience_date(
    raw: str | None, *, is_end: bool, today: date
) -> date:
    """Parse a resume date string into a half-open interval boundary date."""
    if is_end and is_present_marker(raw):
        return today
    text = (raw or "").strip()
    if not text:
        raise ValueError("Missing start date for experience entry.")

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
    months_float = months + (end.day - start.day) / _DAYS_PER_MONTH
    return max(0.0, months_float)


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
    total = sum(_interval_months(s, e) for s, e in _merge_intervals(intervals))
    return round(total, 1)


def calculate_experience_duration(
    roles: Sequence[dict[str, Any]],
    *,
    today: date | None = None,
) -> dict[str, Any]:
    """Compute per-role months, merged total months, and professional-only months."""
    ref_today = today or date.today()
    per_role: list[dict[str, Any]] = []
    all_intervals: list[tuple[date, date]] = []
    professional_intervals: list[tuple[date, date]] = []

    for item in roles:
        role_name = str(item.get("role") or "").strip()
        company = str(item.get("company") or "").strip()
        start_raw = str(item.get("start") or "").strip()
        end_raw = item.get("end_or_present")
        role_type = str(item.get("type") or "").strip()

        start_dt = parse_experience_date(start_raw, is_end=False, today=ref_today)
        end_dt = parse_experience_date(
            None if end_raw is None else str(end_raw),
            is_end=True,
            today=ref_today,
        )
        months = round(_interval_months(start_dt, end_dt), 1)
        is_intern = is_internship_type(role_type, role_name)

        all_intervals.append((start_dt, end_dt))
        if not is_intern:
            professional_intervals.append((start_dt, end_dt))

        per_role.append(
            {
                "role": role_name,
                "company": company,
                "start": start_raw,
                "end_or_present": "Present" if is_present_marker(None if end_raw is None else str(end_raw)) else str(end_raw).strip(),
                "type": role_type or ("internship" if is_intern else "professional"),
                "is_internship": is_intern,
                "months": months,
            }
        )

    total_all = _sum_merged_months(all_intervals)
    total_prof = _sum_merged_months(professional_intervals)
    return {
        "as_of": ref_today.isoformat(),
        "roles": per_role,
        "total_months_including_internships": total_all,
        "total_years_including_internships": round(total_all / 12.0, 2),
        "total_months_excluding_internships": total_prof,
        "total_years_excluding_internships": round(total_prof / 12.0, 2),
    }
