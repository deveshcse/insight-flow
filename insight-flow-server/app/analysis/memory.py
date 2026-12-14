"""Conversation memory helpers: asked denylist, reuse, preamble flags."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.agent_decision import has_usable_query_result
from app.agents.intent import classify_question_intent
from app.agents.question_similarity import normalize_question
from app.analysis.models import ConversationMessage

_FAILED_ANSWER_MARKERS = (
    "no pandas result was produced",
    "could not complete the analysis",
    "tool execution results",
    "omitted from the execution payload",
    "was not executed in the final tool output",
)


async def list_asked_questions(
    session: AsyncSession, *, conversation_id: UUID
) -> list[str]:
    """Prior analytical user asks + suggested follow-ups (skip chitchat)."""
    result = await session.execute(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.asc())
    )
    asked: list[str] = []
    seen: set[str] = set()
    for message in result.scalars().all():
        candidates: list[str] = []
        if message.role == "user" and (message.content or "").strip():
            text = message.content.strip()
            if classify_question_intent(text) == "conversational":
                continue
            candidates.append(text)
        elif message.role == "assistant" and isinstance(message.meta, dict):
            next_question = message.meta.get("next_question")
            if isinstance(next_question, dict):
                question = str(next_question.get("question") or "").strip()
                if question:
                    candidates.append(question)
        for item in candidates:
            key = item.casefold()
            if key in seen:
                continue
            seen.add(key)
            asked.append(item)
    return asked


async def has_prior_analysis(
    session: AsyncSession, *, conversation_id: UUID, exclude_question: str
) -> bool:
    """True when an earlier non-lightweight analysis answer exists in the thread."""
    result = await session.execute(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.asc())
    )
    rows = list(result.scalars().all())
    current = (exclude_question or "").strip().casefold()
    for message in rows:
        if message.role != "assistant":
            continue
        meta = message.meta if isinstance(message.meta, dict) else {}
        if meta.get("lightweight"):
            continue
        if not (message.content or "").strip():
            continue
        return True
    for message in rows:
        if message.role != "user":
            continue
        text = (message.content or "").strip()
        if not text or text.casefold() == current:
            continue
        if classify_question_intent(text) == "analysis":
            return True
    return False


async def find_reusable_answer(
    session: AsyncSession, *, conversation_id: UUID, question: str
) -> dict[str, Any] | None:
    """Return a prior assistant payload when the user repeats an analysis ask."""
    target = (question or "").strip()
    if not target or classify_question_intent(target) != "analysis":
        return None
    result = await session.execute(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.asc())
    )
    rows = list(result.scalars().all())
    # Drop the just-persisted current user message.
    if (
        rows
        and rows[-1].role == "user"
        and (rows[-1].content or "").strip().casefold() == target.casefold()
    ):
        rows = rows[:-1]

    target_norm = normalize_question(target)
    for index, message in enumerate(rows):
        if message.role != "user":
            continue
        prior_q = (message.content or "").strip()
        if not prior_q:
            continue
        if normalize_question(prior_q) != target_norm:
            continue
        if index + 1 >= len(rows) or rows[index + 1].role != "assistant":
            continue
        assistant = rows[index + 1]
        meta = assistant.meta if isinstance(assistant.meta, dict) else {}
        # Only replay full analysis answers (not chat / suggest / prior reuse).
        if meta.get("lightweight") or meta.get("reused"):
            continue
        if meta.get("analysis_failed") or meta.get("cancelled") or meta.get("error"):
            continue
        if not has_usable_query_result({"query_result": meta.get("query_result")}):
            continue
        content = (assistant.content or "").strip()
        if not content:
            continue
        lowered = content.casefold()
        if any(marker in lowered for marker in _FAILED_ANSWER_MARKERS):
            continue
        return {
            "content": content,
            "meta": meta,
            "matched_question": prior_q,
        }
    return None
