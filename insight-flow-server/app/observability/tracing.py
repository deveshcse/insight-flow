"""LangSmith helpers — redaction + shared process_inputs for @traceable."""

from __future__ import annotations

import os
from typing import Any


def apply_langsmith_env() -> None:
    """Copy Settings LangSmith fields into os.environ for the LangSmith SDK.

    ``pydantic-settings`` reads ``.env`` into Settings, but LangChain/LangSmith
    only look at process environment variables.
    """
    from app.core.config import get_settings

    settings = get_settings()
    if settings.langsmith_api_key.strip():
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key.strip()
    os.environ["LANGSMITH_TRACING"] = (
        "true" if settings.langsmith_tracing else "false"
    )
    project = settings.langsmith_project.strip()
    if project:
        os.environ["LANGSMITH_PROJECT"] = project
    workspace = settings.langsmith_workspace_id.strip()
    if workspace:
        os.environ["LANGSMITH_WORKSPACE_ID"] = workspace
    endpoint = settings.langsmith_endpoint.strip()
    if endpoint:
        os.environ["LANGSMITH_ENDPOINT"] = endpoint


def redact_trace_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """Strip bytes / DataFrames before LangSmith upload."""
    out: dict[str, Any] = {}
    for key, value in inputs.items():
        if key in {"csv_bytes", "content"} and isinstance(value, (bytes, bytearray)):
            out[key] = f"<{len(value)} bytes>"
            continue
        if key in {"df", "dfs"}:
            out[key] = _summarize_frames(value)
            continue
        if key == "frames" and isinstance(value, list):
            out[key] = [_summarize_frame_input(item) for item in value]
            continue
        if key == "state" and isinstance(value, dict):
            out[key] = _summarize_state(value)
            continue
        if key == "code" and isinstance(value, str) and len(value) > 4000:
            out[key] = value[:4000] + "…<truncated>"
            continue
        if key == "question" and isinstance(value, str) and len(value) > 500:
            out[key] = value[:500] + "…"
            continue
        out[key] = value
    return out


def _summarize_frames(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(alias): _frame_shape(frame) for alias, frame in value.items()
        }
    return _frame_shape(value)


def _frame_shape(frame: Any) -> str:
    shape = getattr(frame, "shape", None)
    if shape is not None:
        try:
            return f"<DataFrame {int(shape[0])}x{int(shape[1])}>"
        except (TypeError, ValueError, IndexError):
            pass
    return "<DataFrame>"


def _summarize_frame_input(item: Any) -> dict[str, Any]:
    if isinstance(item, dict):
        raw = item.get("csv_bytes")
        return {
            "document_id": item.get("document_id"),
            "filename": item.get("filename"),
            "bytes": len(raw) if isinstance(raw, (bytes, bytearray)) else None,
        }
    raw = getattr(item, "csv_bytes", None)
    return {
        "document_id": getattr(item, "document_id", None),
        "filename": getattr(item, "filename", None),
        "bytes": len(raw) if isinstance(raw, (bytes, bytearray)) else None,
    }


def _summarize_state(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "question": str(state.get("question") or "")[:500],
        "filename": state.get("filename"),
        "document_id": state.get("document_id"),
        "has_query_result": bool(state.get("query_result")),
        "has_error": bool(state.get("error")),
        "plan_steps": len(state.get("plan_steps") or []),
    }
