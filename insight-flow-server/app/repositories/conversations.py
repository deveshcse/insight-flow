from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.conversation import Conversation, ConversationMessage


async def create_conversation(
    session: AsyncSession,
    *,
    conversation_id: UUID,
    user_id: UUID,
    document_id: UUID | None,
    title: str | None,
    thread_id: str,
) -> Conversation:
    conversation = Conversation(
        id=conversation_id,
        user_id=user_id,
        document_id=document_id,
        title=title,
        thread_id=thread_id,
    )
    session.add(conversation)
    await session.flush()
    return conversation


async def get_for_user(
    session: AsyncSession, *, conversation_id: UUID, user_id: UUID
) -> Conversation | None:
    result = await session.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def list_for_user(session: AsyncSession, user_id: UUID) -> list[Conversation]:
    result = await session.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    return list(result.scalars().all())


async def add_message(
    session: AsyncSession,
    *,
    conversation: Conversation,
    role: str,
    content: str,
    meta: dict[str, Any] | None = None,
) -> ConversationMessage:
    message = ConversationMessage(
        conversation_id=conversation.id,
        role=role,
        content=content,
        meta=meta,
    )
    conversation.updated_at = datetime.now(UTC)
    session.add(message)
    session.add(conversation)
    await session.flush()
    return message


async def list_asked_questions(
    session: AsyncSession, *, conversation_id: UUID
) -> list[str]:
    """Prior user questions + previously suggested follow-ups for this thread."""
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
            candidates.append(message.content.strip())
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
