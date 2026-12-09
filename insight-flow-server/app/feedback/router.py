from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.feedback import service as feedback_service
from app.feedback.schemas import AnswerFeedbackCreate, AnswerFeedbackPublic

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post(
    "/responses",
    response_model=AnswerFeedbackPublic,
    status_code=status.HTTP_201_CREATED,
)
async def submit_answer_feedback(
    payload: AnswerFeedbackCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnswerFeedbackPublic:
    return await feedback_service.submit_answer_feedback(
        session, user=current_user, payload=payload
    )
