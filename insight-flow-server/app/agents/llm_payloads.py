"""Truncate / slim payloads before sending them to LLMs (input TPM)."""

from __future__ import annotations

from typing import Any

PROFILE_TEXT_CHARS = 2_500
USER_CONTEXT_CHARS = 1_000
DATA_HANDLING_CHARS = 800
CODE_CHARS = 6_000
RESULT_ROWS = 40
RESULT_CELL_CHARS = 120
COLUMN_LIMIT = 48
CATEGORICAL_LIMIT = 8
ASKED_QUESTIONS_LIMIT = 24
LIST_ITEM_LIMIT = 12


def truncate_text(value: Any, max_chars: int) -> str:
    text = str(value or "")
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return f"{text[: max_chars - 1]}…"


def slim_columns(columns: list[Any] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for raw in (columns or [])[:COLUMN_LIMIT]:
        if not isinstance(raw, dict):
            continue
        cats = raw.get("categorical_values") or raw.get("categories") or []
        if isinstance(cats, list):
            cats = [truncate_text(c, 40) for c in cats[:CATEGORICAL_LIMIT]]
        else:
            cats = []
        item: dict[str, Any] = {
            "name": raw.get("name") or raw.get("display_name"),
            "display_name": raw.get("display_name"),
            "dtype": raw.get("dtype") or raw.get("inferred_type"),
            "null_count": raw.get("null_count"),
            "unique_count": raw.get("unique_count"),
        }
        if cats:
            item["categorical_values"] = cats
        if raw.get("description"):
            item["description"] = truncate_text(raw.get("description"), 160)
        out.append(item)
    return out


def slim_dq_report(dq: dict[str, Any] | None) -> dict[str, Any]:
    report = dq if isinstance(dq, dict) else {}
    return {
        "summary": truncate_text(report.get("summary"), 600),
        "issues_found": report.get("issues_found", 0),
        "applied": (report.get("applied") or [])[:LIST_ITEM_LIMIT],
        "excluded_by_default": (report.get("excluded_by_default") or [])[
            :LIST_ITEM_LIMIT
        ],
        "normalizations": (report.get("normalizations") or [])[:LIST_ITEM_LIMIT],
        "implicit_filters": (report.get("implicit_filters") or [])[:LIST_ITEM_LIMIT],
        "applied_fixes": (report.get("applied_fixes") or [])[:LIST_ITEM_LIMIT],
        "warnings": (report.get("warnings") or [])[:LIST_ITEM_LIMIT],
        "deferred": (report.get("deferred") or [])[:8],
        "rows_before": report.get("rows_before"),
        "rows_after": report.get("rows_after"),
        "analysis_status": report.get("analysis_status"),
        "data_handling": truncate_text(
            report.get("data_handling"), DATA_HANDLING_CHARS
        ),
        "residual_signals": (report.get("residual_signals") or [])[:8],
        "residual_signal_kinds": [
            s.get("kind")
            for s in (report.get("residual_signals") or [])
            if isinstance(s, dict) and s.get("kind")
        ][:12],
    }


def slim_sample_rows(rows: list[Any] | None, *, limit: int = 3) -> list[Any]:
    out: list[Any] = []
    for row in (rows or [])[:limit]:
        if isinstance(row, dict):
            out.append(
                {
                    str(k): truncate_text(v, RESULT_CELL_CHARS)
                    for k, v in list(row.items())[:COLUMN_LIMIT]
                }
            )
        else:
            out.append(truncate_text(row, RESULT_CELL_CHARS))
    return out


def _slim_row_list(rows: list[Any]) -> list[Any]:
    slim_rows: list[Any] = []
    for row in rows[:RESULT_ROWS]:
        if isinstance(row, dict):
            slim_rows.append(
                {
                    str(k): truncate_text(v, RESULT_CELL_CHARS)
                    for k, v in list(row.items())[:COLUMN_LIMIT]
                }
            )
        else:
            slim_rows.append(truncate_text(row, RESULT_CELL_CHARS))
    return slim_rows


def _slim_result_payload(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    out = dict(payload)
    rows = out.get("rows")
    if isinstance(rows, list):
        out["rows"] = _slim_row_list(rows)
        if len(rows) > RESULT_ROWS:
            out["rows_truncated"] = True
            out["rows_total"] = len(rows)
    chart = out.get("chart")
    if isinstance(chart, dict):
        chart_out = dict(chart)
        data = chart_out.get("data")
        if isinstance(data, list):
            chart_out["data"] = _slim_row_list(data)
            if len(data) > RESULT_ROWS:
                chart_out["data_truncated"] = True
                chart_out["data_total"] = len(data)
        out["chart"] = chart_out
    if "value" in out:
        value = out.get("value")
        if isinstance(value, dict):
            out["value"] = {
                str(k): truncate_text(v, RESULT_CELL_CHARS)
                for k, v in list(value.items())[:COLUMN_LIMIT]
            }
        else:
            out["value"] = truncate_text(value, RESULT_CELL_CHARS * 4)
    return out


def slim_query_result(result: Any) -> Any:
    """Keep UI/state result intact; only slim copies passed into LLM prompts."""
    if not isinstance(result, dict):
        return result
    out = dict(result)
    if "code" in out:
        out["code"] = slim_code(out.get("code"))
    nested = out.get("result")
    if isinstance(nested, dict):
        out["result"] = _slim_result_payload(nested)
    elif isinstance(out.get("rows"), list):
        out["rows"] = _slim_row_list(out["rows"])
        if len(result.get("rows") or []) > RESULT_ROWS:
            out["rows_truncated"] = True
            out["rows_total"] = len(result["rows"])
    preview = out.get("preview")
    if isinstance(preview, list) and len(preview) > RESULT_ROWS:
        out["preview"] = preview[:RESULT_ROWS]
    return out


def slim_code(code: Any) -> str | None:
    text = str(code or "").strip()
    if not text:
        return None
    return truncate_text(text, CODE_CHARS)


def slim_asked_questions(asked: list[str] | None) -> list[str]:
    items = [str(q).strip() for q in (asked or []) if str(q).strip()]
    if len(items) <= ASKED_QUESTIONS_LIMIT:
        return items
    return items[-ASKED_QUESTIONS_LIMIT:]


def slim_profile_payload(
    *,
    filename: str,
    profile: dict[str, Any],
) -> dict[str, Any]:
    columns = profile.get("columns") or []
    return {
        "filename": filename,
        "row_count": profile.get("row_count") or (profile.get("shape") or [None])[0],
        "column_count": profile.get("column_count")
        or (profile.get("shape") or [None, None])[1]
        or len(columns),
        "duplicate_row_count": profile.get("duplicate_row_count"),
        "warnings": (profile.get("warnings") or [])[:LIST_ITEM_LIMIT],
        "notes": (profile.get("notes") or [])[:LIST_ITEM_LIMIT],
        "long_format": profile.get("long_format"),
        "columns": slim_columns(columns),
        "sample_rows": slim_sample_rows(profile.get("sample_rows") or [], limit=3),
        "profile_text": truncate_text(
            profile.get("profile_text") or "", PROFILE_TEXT_CHARS
        ),
    }
