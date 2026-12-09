from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis.conversation_docs import conversation_documents_public
from app.analysis.schemas import (
    ConversationDetail,
    ConversationMessagePublic,
)
from app.auth.models import User
from app.feedback import repository as feedback_repo
from app.feedback.schemas import (
    AdminFeedbackListResponse,
    AdminFeedbackRow,
    AdminFeedbackStatusPatch,
    AnswerFeedbackCreate,
    AnswerFeedbackPublic,
)

ANSWER_SNAPSHOT_MAX = 8_000
QUESTION_SNAPSHOT_MAX = 4_000


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return f"{text[: limit - 1]}…"


def _admin_row(
    feedback, user: User
) -> AdminFeedbackRow:
    return AdminFeedbackRow(
        id=feedback.id,
        user_id=feedback.user_id,
        user_email=user.email,
        user_name=user.name,
        conversation_id=feedback.conversation_id,
        message_id=feedback.message_id,
        reason=feedback.reason,
        reason_text=feedback.reason_text,
        comment=feedback.comment,
        answer_snapshot=feedback.answer_snapshot,
        question_snapshot=feedback.question_snapshot,
        status=feedback.status,
        created_at=feedback.created_at,
    )


async def submit_answer_feedback(
    session: AsyncSession,
    *,
    user: User,
    payload: AnswerFeedbackCreate,
) -> AnswerFeedbackPublic:
    message = await feedback_repo.get_owned_assistant_message(
        session,
        user_id=user.id,
        conversation_id=payload.conversation_id,
        message_id=payload.message_id,
    )
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assistant message not found",
        )

    question_snapshot = (
        _truncate(payload.question_snapshot, QUESTION_SNAPSHOT_MAX)
        if payload.question_snapshot
        else None
    )

    try:
        row = await feedback_repo.create_feedback(
            session,
            user_id=user.id,
            conversation_id=payload.conversation_id,
            message_id=payload.message_id,
            reason=payload.reason,
            reason_text=payload.reason_text,
            comment=payload.comment,
            answer_snapshot=_truncate(message.content, ANSWER_SNAPSHOT_MAX),
            question_snapshot=question_snapshot,
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Feedback already submitted for this answer",
        ) from None

    return AnswerFeedbackPublic.model_validate(row)


async def list_admin_feedback(
    session: AsyncSession,
) -> AdminFeedbackListResponse:
    rows = await feedback_repo.list_feedback_for_admin(session)
    return AdminFeedbackListResponse(
        items=[_admin_row(feedback, user) for feedback, user in rows]
    )


async def get_admin_feedback(
    session: AsyncSession, *, feedback_id: UUID
) -> AdminFeedbackRow:
    row = await feedback_repo.get_feedback_for_admin(
        session, feedback_id=feedback_id
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Not found"
        )
    feedback, user = row
    return _admin_row(feedback, user)


async def patch_admin_feedback_status(
    session: AsyncSession,
    *,
    feedback_id: UUID,
    payload: AdminFeedbackStatusPatch,
) -> AdminFeedbackRow:
    row = await feedback_repo.get_feedback_for_admin(
        session, feedback_id=feedback_id
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Not found"
        )
    feedback, user = row
    feedback.status = payload.status
    await session.commit()
    await session.refresh(feedback)
    return _admin_row(feedback, user)


async def get_admin_conversation(
    session: AsyncSession, *, conversation_id: UUID
) -> ConversationDetail:
    conversation = await feedback_repo.get_conversation_for_admin(
        session, conversation_id=conversation_id
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Not found"
        )
    return ConversationDetail(
        id=conversation.id,
        document_id=conversation.document_id,
        title=conversation.title,
        thread_id=conversation.thread_id,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        documents=conversation_documents_public(conversation),
        messages=[
            ConversationMessagePublic.model_validate(message)
            for message in conversation.messages
        ],
    )

