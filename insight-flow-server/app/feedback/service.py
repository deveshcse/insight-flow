from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.feedback import repository as feedback_repo
from app.feedback.schemas import (
    AdminFeedbackListResponse,
    AdminFeedbackRow,
    AnswerFeedbackCreate,
    AnswerFeedbackPublic,
)

ANSWER_SNAPSHOT_MAX = 8_000
QUESTION_SNAPSHOT_MAX = 4_000


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return f"{text[: limit - 1]}…"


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
    items = [
        AdminFeedbackRow(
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
            created_at=feedback.created_at,
        )
        for feedback, user in rows
    ]
    return AdminFeedbackListResponse(items=items)
