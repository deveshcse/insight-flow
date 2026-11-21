"""Small helpers for the AG-UI run entrypoint."""

from __future__ import annotations

from ag_ui.core import CustomEvent

from app.services.agui_service.context import AguiRunContext


def friendly_run_error(detail: str) -> str:
    lower = detail.lower()
    if "NOT_FOUND" in detail or "no longer available" in lower:
        return (
            "LLM model unavailable. Pick another model in the chat "
            "dropdown, or set DEFAULT_LLM_MODEL and restart the API."
        )
    if "503" in detail or "unavailable" in lower or "high demand" in lower:
        return (
            "LLM provider is temporarily unavailable (high demand). "
            "Switch model in the dropdown and retry."
        )
    return detail


def emit_run_meta(ctx: AguiRunContext) -> CustomEvent:
    return CustomEvent(
        name="run_meta",
        value={
            "conversation_id": str(ctx.conversation.id),
            "created": ctx.created_new,
            "document_ids": ctx.document_ids,
        },
    )
