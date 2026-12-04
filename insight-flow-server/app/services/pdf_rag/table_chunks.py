"""Detect and row-split Markdown tables without breaking mid-row."""

from __future__ import annotations

import re

# Matches a Markdown table separator row like `| --- | :---: | ---: |` or `--- | ---`.
_TABLE_SEP_RE = re.compile(
    r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$"
)


def _is_table_row(line: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and "|" in stripped


def _is_separator_row(line: str) -> bool:
    return bool(_TABLE_SEP_RE.match(line))


def split_markdown_segments(text: str) -> list[tuple[str, str]]:
    """Split Markdown text into ordered ('text' | 'table', content) segments."""
    lines = text.splitlines()
    segments: list[tuple[str, str]] = []
    text_buf: list[str] = []
    idx = 0
    total = len(lines)

    while idx < total:
        if (
            idx + 1 < total
            and _is_table_row(lines[idx])
            and _is_separator_row(lines[idx + 1])
        ):
            if text_buf:
                body = "\n".join(text_buf).strip()
                if body:
                    segments.append(("text", body))
                text_buf = []

            table_lines = [lines[idx], lines[idx + 1]]
            idx += 2
            while idx < total and _is_table_row(lines[idx]):
                table_lines.append(lines[idx])
                idx += 1
            segments.append(("table", "\n".join(table_lines).strip()))
            continue

        text_buf.append(lines[idx])
        idx += 1

    if text_buf:
        body = "\n".join(text_buf).strip()
        if body:
            segments.append(("text", body))

    return segments


def split_table_by_rows(table_text: str, *, max_chars: int) -> list[str]:
    """Keep a table whole if it fits; else split on whole rows repeating header."""
    cleaned = table_text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    lines = cleaned.splitlines()
    if len(lines) <= 2:
        return [cleaned]

    header_block = f"{lines[0]}\n{lines[1]}"
    body_rows = lines[2:]
    pieces: list[str] = []
    current_rows: list[str] = []
    current_len = len(header_block)

    for row in body_rows:
        added_len = 1 + len(row)  # newline + row
        if current_rows and current_len + added_len > max_chars:
            pieces.append("\n".join([header_block, *current_rows]))
            current_rows = [row]
            current_len = len(header_block) + added_len
        else:
            current_rows.append(row)
            current_len += added_len

    if current_rows:
        pieces.append("\n".join([header_block, *current_rows]))

    return pieces
