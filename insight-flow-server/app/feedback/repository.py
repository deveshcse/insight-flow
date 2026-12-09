from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.analysis.models import (
    Conversation,
    ConversationDocument,
    ConversationMessage,
)
from app.auth.models import User
from app.documents.models import Document
from app.feedback.models import ResponseFeedback


async def get_owned_assistant_message(
    session: AsyncSession,
    *,
    user_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
) -> ConversationMessage | None:
    result = await session.execute(
        select(ConversationMessage)
        .join(
            Conversation,
            Conversation.id == ConversationMessage.conversation_id,
        )
        .where(
            ConversationMessage.id == message_id,
            ConversationMessage.conversation_id == conversation_id,
            ConversationMessage.role == "assistant",
            Conversation.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def create_feedback(
    session: AsyncSession,
    *,
    user_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    reason: str,
    reason_text: str | None,
    comment: str | None,
    answer_snapshot: str,
    question_snapshot: str | None,
) -> ResponseFeedback:
    row = ResponseFeedback(
        user_id=user_id,
        conversation_id=conversation_id,
        message_id=message_id,
        reason=reason,
        reason_text=reason_text,
        comment=comment,
        answer_snapshot=answer_snapshot,
        question_snapshot=question_snapshot,
        status="new",
    )
    session.add(row)
    await session.flush()
    return row


async def list_feedback_for_admin(
    session: AsyncSession,
) -> list[tuple[ResponseFeedback, User]]:
    result = await session.execute(
        select(ResponseFeedback, User)
        .join(User, User.id == ResponseFeedback.user_id)
        .order_by(ResponseFeedback.created_at.desc())
    )
    return list(result.all())


async def get_feedback_for_admin(
    session: AsyncSession, *, feedback_id: UUID
) -> tuple[ResponseFeedback, User] | None:
    result = await session.execute(
        select(ResponseFeedback, User)
        .join(User, User.id == ResponseFeedback.user_id)
        .where(ResponseFeedback.id == feedback_id)
    )
    return result.one_or_none()


async def get_conversation_for_admin(
    session: AsyncSession, *, conversation_id: UUID
) -> Conversation | None:
    result = await session.execute(
        select(Conversation)
        .options(
            selectinload(Conversation.messages),
            selectinload(Conversation.document_links)
            .selectinload(ConversationDocument.document)
            .selectinload(Document.columns),
        )
        .where(Conversation.id == conversation_id)
    )
    return result.scalar_one_or_none()
