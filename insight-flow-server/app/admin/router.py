from uuid import UUID

from fastapi import APIRouter, Depends, Query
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
from app.usage import admin_service as usage_admin_service
from app.usage.admin_schemas import (
    UsageRunListResponse,
    UsageSummaryResponse,
    UsageUserListResponse,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=AdminUserListResponse)
async def list_users(
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> AdminUserListResponse:
    return await admin_service.list_users(session)


@router.get("/usage/summary", response_model=UsageSummaryResponse)
async def usage_summary(
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> UsageSummaryResponse:
    return await usage_admin_service.get_usage_summary(session)


@router.get("/usage/users", response_model=UsageUserListResponse)
async def usage_users(
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> UsageUserListResponse:
    return await usage_admin_service.list_usage_users(session)


@router.get("/usage/runs", response_model=UsageRunListResponse)
async def usage_runs(
    session: AsyncSession = Depends(get_db),
    _admin: User = Depends(get_current_admin),
    user_id: UUID | None = Query(default=None),
    ask_path: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> UsageRunListResponse:
    return await usage_admin_service.list_usage_runs(
        session, user_id=user_id, ask_path=ask_path, limit=limit
    )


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
