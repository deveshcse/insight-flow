"""Parse AG-UI RunAgentInput into resume/document/question helpers."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from ag_ui.core.types import RunAgentInput


def forwarded_props(input_data: RunAgentInput) -> dict[str, Any]:
    props = input_data.forwarded_props or {}
    if isinstance(props, dict):
        return props
    if hasattr(props, "model_dump"):
        return props.model_dump()
    return {}


def latest_user_text(messages: list[Any]) -> str:
    for message in reversed(messages or []):
        role = getattr(message, "role", None)
        if role != "user":
            continue
        content = getattr(message, "content", "")
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            parts: list[str] = []
            for part in content:
                text = getattr(part, "text", None)
                if text:
                    parts.append(str(text))
                elif isinstance(part, dict) and part.get("text"):
                    parts.append(str(part["text"]))
            joined = " ".join(parts).strip()
            if joined:
                return joined
    return ""


def resume_command_value(input_data: RunAgentInput) -> Any | None:
    """Map AG-UI ResumeEntry list → LangGraph Command(resume=…)."""
    entries = getattr(input_data, "resume", None) or []
    if not entries:
        return None
    if len(entries) == 1:
        entry = entries[0]
        status_value = getattr(entry, "status", None)
        if isinstance(entry, dict):
            status_value = entry.get("status")
            payload = entry.get("payload")
        else:
            payload = getattr(entry, "payload", None)
        if str(status_value).lower() == "cancelled":
            return {"approved": False, "cancelled": True}
        if isinstance(payload, dict):
            return payload
        if payload is None:
            return {"approved": True, "status": "resolved"}
        return payload

    mapped: dict[str, Any] = {}
    for entry in entries:
        if isinstance(entry, dict):
            interrupt_id = str(
                entry.get("interruptId") or entry.get("interrupt_id") or ""
            )
            status_value = entry.get("status")
            payload = entry.get("payload")
        else:
            interrupt_id = str(
                getattr(entry, "interrupt_id", None)
                or getattr(entry, "interruptId", None)
                or ""
            )
            status_value = getattr(entry, "status", None)
            payload = getattr(entry, "payload", None)
        if str(status_value).lower() == "cancelled":
            mapped[interrupt_id] = {"approved": False, "cancelled": True}
        elif isinstance(payload, dict):
            mapped[interrupt_id] = payload
        else:
            mapped[interrupt_id] = {"approved": True, "status": "resolved"}
    return mapped


def parse_document_ids(props: dict[str, Any]) -> list[UUID]:
    raw_ids = props.get("document_ids") or []
    document_ids: list[UUID] = []
    if isinstance(raw_ids, list):
        document_ids = [UUID(str(item)) for item in raw_ids if item]
    if props.get("document_id"):
        primary_id = UUID(str(props["document_id"]))
        if primary_id not in document_ids:
            document_ids.insert(0, primary_id)
    return document_ids
