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
    # Client-side timestamp (not server now()) so consecutive user/assistant
    # inserts in one transaction do not share the same created_at.
    now = datetime.now(UTC)
    message = ConversationMessage(
        conversation_id=conversation.id,
        role=role,
        content=content,
        meta=meta,
        created_at=now,
    )
    conversation.updated_at = now
    session.add(message)
    session.add(conversation)
    await session.flush()
    return message
