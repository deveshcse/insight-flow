from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import service as admin_service
from app.admin.dependencies import get_current_admin
from app.admin.schemas import AdminUserListResponse
from app.analysis.schemas import ConversationDetail
from app.auth.models import User
from app.db.session import get_db
from app.feedback import service as feedback_service
from app.feedback.schemas import (
    AdminFeedbackListResponse,
    AdminFeedbackRow,
    AdminFeedbackStatusPatch,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=AdminUserListResponse)
async def list_users(
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> AdminUserListResponse:
    return await admin_service.list_users(session)


@router.get("/feedback", response_model=AdminFeedbackListResponse)
async def list_feedback(
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> AdminFeedbackListResponse:
    return await feedback_service.list_admin_feedback(session)


@router.get("/feedback/{feedback_id}", response_model=AdminFeedbackRow)
async def get_feedback(
    feedback_id: UUID,
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> AdminFeedbackRow:
    return await feedback_service.get_admin_feedback(
        session, feedback_id=feedback_id
    )


@router.patch("/feedback/{feedback_id}", response_model=AdminFeedbackRow)
async def patch_feedback_status(
    feedback_id: UUID,
    payload: AdminFeedbackStatusPatch,
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> AdminFeedbackRow:
    return await feedback_service.patch_admin_feedback_status(
        session, feedback_id=feedback_id, payload=payload
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetail,
)
async def get_conversation(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> ConversationDetail:
    return await feedback_service.get_admin_conversation(
        session, conversation_id=conversation_id
    )
