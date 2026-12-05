from uuid import UUID

from ag_ui.core.types import RunAgentInput
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.llm.runtime import list_llm_options
from app.auth.models import User
from app.analysis.schemas import (
    AskRequest,
    AskResponse,
    ConversationDetail,
    ConversationPublic,
    LlmOptionsResponse,
    SuggestionsRequest,
    SuggestionsResponse,
)
from app.analysis import service as analysis_service
from app.analysis.agui import stream_agui_run
from app.settings import service as llm_credential_service

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("/llm-options", response_model=LlmOptionsResponse)
async def llm_options(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LlmOptionsResponse:
    user_providers = await llm_credential_service.providers_configured_for_user(
        session, user_id=current_user.id
    )
    return LlmOptionsResponse.model_validate(
        list_llm_options(user_providers=user_providers)
    )


@router.post("/suggestions", response_model=SuggestionsResponse)
async def suggest_questions(
    payload: SuggestionsRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SuggestionsResponse:
    return await analysis_service.suggest_questions(
        session, user=current_user, payload=payload
    )


@router.post("/ask", response_model=AskResponse)
async def ask_question(
    payload: AskRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AskResponse:
    return await analysis_service.ask(session, user=current_user, payload=payload)


@router.post("/agui")
async def agui_run(
    input_data: RunAgentInput,
    request: Request,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    accept = request.headers.get("accept")
    generator = stream_agui_run(
        session,
        user=current_user,
        input_data=input_data,
        accept=accept,
        request=request,
    )
    # Peek content type from encoder defaults (text/event-stream).
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", response_model=list[ConversationPublic])
async def list_conversations(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ConversationPublic]:
    return await analysis_service.list_conversations(session, user=current_user)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationDetail:
    return await analysis_service.get_conversation(
        session, user=current_user, conversation_id=conversation_id
    )
