from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.conversation import Conversation, ConversationDocument, ConversationMessage
from app.models.document import Document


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
    if document_id is not None:
        await attach_document(
            session,
            conversation=conversation,
            document_id=document_id,
        )
    return conversation


async def get_for_user(
    session: AsyncSession, *, conversation_id: UUID, user_id: UUID
) -> Conversation | None:
    result = await session.execute(
        select(Conversation)
        .options(
            selectinload(Conversation.messages),
            selectinload(Conversation.document_links).selectinload(
                ConversationDocument.document
            ).selectinload(Document.columns),
        )
        .where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def list_for_user(session: AsyncSession, user_id: UUID) -> list[Conversation]:
    result = await session.execute(
        select(Conversation)
        .options(
            selectinload(Conversation.document_links).selectinload(
                ConversationDocument.document
            ).selectinload(Document.columns),
        )
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    return list(result.scalars().all())


async def list_attached_documents(
    session: AsyncSession, *, conversation_id: UUID
) -> list[Document]:
    result = await session.execute(
        select(Document)
        .join(
            ConversationDocument,
            ConversationDocument.document_id == Document.id,
        )
        .options(selectinload(Document.columns))
        .where(ConversationDocument.conversation_id == conversation_id)
        .order_by(ConversationDocument.position.asc(), ConversationDocument.attached_at.asc())
    )
    return list(result.scalars().all())


async def attach_document(
    session: AsyncSession,
    *,
    conversation: Conversation,
    document_id: UUID,
) -> ConversationDocument:
    """Idempotently attach a document; returns existing link if already attached."""
    existing = await session.get(
        ConversationDocument,
        (conversation.id, document_id),
    )
    if existing:
        return existing

    result = await session.execute(
        select(func.coalesce(func.max(ConversationDocument.position), -1)).where(
            ConversationDocument.conversation_id == conversation.id
        )
    )
    next_position = int(result.scalar_one()) + 1
    link = ConversationDocument(
        conversation_id=conversation.id,
        document_id=document_id,
        position=next_position,
    )
    session.add(link)
    await session.flush()
    return link


async def ensure_documents_attached(
    session: AsyncSession,
    *,
    conversation: Conversation,
    document_ids: list[UUID],
) -> None:
    for document_id in document_ids:
        await attach_document(
            session, conversation=conversation, document_id=document_id
        )


async def set_last_active_document(
    session: AsyncSession,
    *,
    conversation: Conversation,
    document_id: UUID,
) -> None:
    conversation.document_id = document_id
    conversation.updated_at = datetime.now(UTC)
    session.add(conversation)
    await session.flush()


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
