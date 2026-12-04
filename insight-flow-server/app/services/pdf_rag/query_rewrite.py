"""Follow-up query rewriting for PDF RAG retrieval using recent chat turns."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any
from uuid import UUID

from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.provider import get_chat_model
from app.models.conversation import ConversationMessage

logger = logging.getLogger(__name__)

MAX_REWRITE_HISTORY_MESSAGES = 6
MAX_TURN_CHARS = 800

_REWRITE_SYSTEM = """Rewrite the user's latest message into a standalone search query for document retrieval.
Rules:
- Use the recent conversation to resolve pronouns, implicit subjects, and follow-ups (e.g., "count it on today" after an experience question -> "total work experience as of today").
- Keep the query concise and faithful to the user's intent.
- If the latest message is already standalone, return it unchanged.
- Output ONLY the standalone query text, with no quotes or explanation."""


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                parts.append(str(part.get("text") or ""))
        return "".join(parts).strip()
    return ""


def _format_history(history: Sequence[dict[str, str]]) -> str:
    recent = list(history)[-MAX_REWRITE_HISTORY_MESSAGES:]
    lines: list[str] = []
    for turn in recent:
        role = str(turn.get("role") or "user").strip().lower()
        label = "User" if role == "user" else "Assistant"
        content = str(turn.get("content") or "").strip()
        if not content:
            continue
        if len(content) > MAX_TURN_CHARS:
            content = content[: MAX_TURN_CHARS - 1] + "…"
        lines.append(f"{label}: {content}")
    return "\n".join(lines)


def rewrite_followup_query(
    question: str,
    history: Sequence[dict[str, str]] | None,
) -> str:
    """Rewrite a follow-up question into a standalone retrieval query.

    Skips the LLM call when there is no history and falls back to the original
    question if the rewrite call fails.
    """
    original = (question or "").strip()
    if not original or not history:
        return original

    formatted_history = _format_history(history)
    if not formatted_history:
        return original

    prompt = (
        f"Conversation history:\n{formatted_history}\n\n"
        f"Latest user message:\n{original}\n\n"
        "Standalone search query:"
    )
    try:
        llm = get_chat_model(temperature=0.0)
        response = llm.invoke(
            [SystemMessage(content=_REWRITE_SYSTEM), HumanMessage(content=prompt)]
        )
        rewritten = _extract_text(getattr(response, "content", response))
        if not rewritten:
            rewritten = original
    except Exception as exc:  # noqa: BLE001
        logger.debug(
            "PDF RAG query rewrite failed (%s); falling back to original=%r",
            exc,
            original,
        )
        return original

    logger.debug(
        "PDF RAG query rewrite | original=%r | rewritten=%r",
        original,
        rewritten,
    )
    return rewritten


async def load_recent_chat_history(
    session: AsyncSession,
    *,
    conversation_id: UUID | None,
    limit: int = MAX_REWRITE_HISTORY_MESSAGES,
    exclude_latest_user_text: str | None = None,
) -> list[dict[str, str]]:
    """Load the most recent user/assistant turns for a conversation."""
    if conversation_id is None:
        return []
    result = await session.execute(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.asc())
    )
    turns: list[dict[str, str]] = []
    for msg in result.scalars().all():
        if msg.role not in ("user", "assistant"):
            continue
        text = (msg.content or "").strip()
        if not text:
            continue
        turns.append({"role": msg.role, "content": text})

    if (
        exclude_latest_user_text
        and turns
        and turns[-1]["role"] == "user"
        and turns[-1]["content"] == exclude_latest_user_text.strip()
    ):
        turns.pop()

    return turns[-limit:]
