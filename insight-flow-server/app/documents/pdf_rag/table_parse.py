"""Parse Markdown table chunks into pandas DataFrames for computation tools."""

from __future__ import annotations

import re

import pandas as pd

_SEPARATOR_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
_NUMBER_NOISE_RE = re.compile(r"[,\s$€£%]")


def _split_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _unique_headers(raw_headers: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    headers: list[str] = []
    for index, raw in enumerate(raw_headers):
        base = raw or f"column_{index + 1}"
        count = seen.get(base, 0)
        seen[base] = count + 1
        headers.append(base if count == 0 else f"{base}_{count + 1}")
    return headers


def parse_markdown_table(table_text: str) -> tuple[list[str], list[list[str]]]:
    """Return (headers, rows) for a pipe table with a separator row."""
    lines = [line for line in table_text.strip().splitlines() if line.strip()]
    if len(lines) < 2 or not _SEPARATOR_RE.match(lines[1]):
        raise ValueError("Chunk is not a Markdown table")
    headers = _unique_headers(_split_row(lines[0]))
    width = len(headers)
    rows = [
        (_split_row(line) + [""] * width)[:width] for line in lines[2:]
    ]
    return headers, rows


def _to_number(value: str) -> float | None:
    cleaned = _NUMBER_NOISE_RE.sub("", value)
    if cleaned in {"", "-", "—", "–"}:
        return None
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    cleaned = cleaned.strip("()")
    try:
        number = float(cleaned)
    except ValueError:
        return None
    return -number if negative else number


def table_to_dataframe(table_text: str) -> pd.DataFrame:
    """Build a DataFrame; columns whose non-empty cells are all numeric become floats."""
    headers, rows = parse_markdown_table(table_text)
    frame = pd.DataFrame(rows, columns=headers)
    for column in frame.columns:
        cells = frame[column].astype(str).str.strip()
        non_empty = cells != ""
        numbers = cells.map(_to_number)
        if non_empty.any() and numbers[non_empty].notna().all():
            frame[column] = numbers
    return frame
