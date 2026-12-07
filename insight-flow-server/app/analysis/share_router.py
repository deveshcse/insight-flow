from uuid import UUID

from ag_ui.core.types import RunAgentInput
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis import share_service
from app.analysis.share_agui import stream_shared_agui_run
from app.analysis.share_schemas import (
    ConversationShareCreateResponse,
    ConversationShareStatus,
    SharedConversationDetail,
)
from app.auth.models import User
from app.core.dependencies import get_current_user
from app.db.session import get_db

router = APIRouter(prefix="/analysis", tags=["analysis-share"])


@router.post(
    "/conversations/{conversation_id}/share",
    response_model=ConversationShareCreateResponse,
)
async def create_conversation_share(
    conversation_id: UUID,
    allow_ask: bool = True,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationShareCreateResponse:
    return await share_service.create_or_rotate_share(
        session,
        user=current_user,
        conversation_id=conversation_id,
        allow_ask=allow_ask,
    )


@router.get(
    "/conversations/{conversation_id}/share",
    response_model=ConversationShareStatus,
)
async def get_conversation_share_status(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationShareStatus:
    return await share_service.share_status(
        session, user=current_user, conversation_id=conversation_id
    )


@router.delete(
    "/conversations/{conversation_id}/share",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_conversation_share(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await share_service.revoke_share(
        session, user=current_user, conversation_id=conversation_id
    )


@router.get("/share/{token}", response_model=SharedConversationDetail)
async def get_shared_conversation(
    token: str,
    session: AsyncSession = Depends(get_db),
) -> SharedConversationDetail:
    return await share_service.get_shared_conversation(
        session, raw_token=token
    )


@router.post("/share/{token}/agui")
async def shared_agui_run(
    token: str,
    input_data: RunAgentInput,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    accept = request.headers.get("accept")
    generator = stream_shared_agui_run(
        session,
        raw_token=token,
        input_data=input_data,
        accept=accept,
        request=request,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
