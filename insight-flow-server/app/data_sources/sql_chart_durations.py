"""Turn interval / duration SQL columns into chartable hours."""

from __future__ import annotations

import re
from typing import Any

DURATION_NAME = re.compile(
    r"time|duration|latency|interval|resolution|age|eta|delay|sla",
    re.I,
)
_DAY_HMS = re.compile(
    r"^(?:(-?\d+)\s+days?,\s*)?(-?\d+):(\d{2}):(\d{2})(?:\.\d+)?$"
)


def seconds_from_duration(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if hasattr(value, "total_seconds") and not hasattr(value, "year"):
        try:
            return float(value.total_seconds())
        except Exception:  # noqa: BLE001
            return None
    if not isinstance(value, str):
        return None
    match = _DAY_HMS.match(value.strip())
    if not match:
        return None
    days = int(match.group(1) or 0)
    hours, minutes, seconds = (
        int(match.group(2)),
        int(match.group(3)),
        int(match.group(4)),
    )
    return days * 86_400 + hours * 3_600 + minutes * 60 + seconds


def normalize_duration_columns(
    columns: list[str], rows: list[dict[str, Any]]
) -> tuple[list[str], list[dict[str, Any]]]:
    """Rewrite duration columns as hours so bar/pie charts can form."""
    if not rows or not columns:
        return columns, rows

    renames: dict[str, str] = {}
    for col in columns:
        seconds_list = [seconds_from_duration(row.get(col)) for row in rows]
        present = [row.get(col) for row in rows if row.get(col) is not None]
        parsed = [s for s in seconds_list if s is not None]
        if not present or len(parsed) / len(present) < 0.8:
            continue
        looks_named = bool(DURATION_NAME.search(col))
        looks_interval_text = any(
            isinstance(row.get(col), str) and _DAY_HMS.match(str(row.get(col)).strip())
            for row in rows
        )
        if not (looks_named or looks_interval_text):
            continue
        hours_key = (
            col if re.search(r"_hours?$|_hrs$", col, re.I) else f"{col}_hours"
        )
        renames[col] = hours_key

    if not renames:
        return columns, rows

    out_cols = [renames.get(c, c) for c in columns]
    out_rows: list[dict[str, Any]] = []
    for row in rows:
        next_row = dict(row)
        for old_key, new_key in renames.items():
            seconds = seconds_from_duration(row.get(old_key))
            if old_key in next_row and old_key != new_key:
                del next_row[old_key]
            next_row[new_key] = (
                None if seconds is None else round(seconds / 3600.0, 4)
            )
        out_rows.append(next_row)
    return out_cols, out_rows
