from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import service as admin_service
from app.admin.dependencies import get_current_admin
from app.admin.schemas import AdminUserListResponse
from app.auth.models import User
from app.db.session import get_db
from app.feedback import service as feedback_service
from app.feedback.schemas import AdminFeedbackListResponse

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
