"""Run authenticated CSV Q&A through LangGraph and persist the thread."""

from __future__ import annotations

from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import run_csv_qa
from app.agents.suggestions import suggest_starter_questions
from app.models.user import User
from app.repositories import conversations as conversation_repo
from app.repositories import documents as document_repo
from app.schemas.analysis import (
    AgentStepPublic,
    AskRequest,
    AskResponse,
    ConversationDetail,
    ConversationMessagePublic,
    ConversationPublic,
    SuggestedQuestionPublic,
    SuggestionsRequest,
    SuggestionsResponse,
)
from app.services import storage_service
from app.services.document_service import (
    _column_dicts_for_analysis,
    build_analysis_profile,
)


def _title_from_question(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 80:
        return cleaned
    return f"{cleaned[:77]}..."


async def suggest_questions(
    session: AsyncSession, *, user: User, payload: SuggestionsRequest
) -> SuggestionsResponse:
    doc = await document_repo.get_for_user(
        session, document_id=payload.document_id, user_id=user.id
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if (doc.file_type or "").lower() != "csv":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Suggestions currently support CSV documents only",
        )
    if not doc.columns_configured_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Review and save columns for this CSV before suggesting questions.",
        )

    try:
        raw = suggest_starter_questions(
            filename=doc.filename,
            profile=build_analysis_profile(doc),
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        detail = str(exc) or exc.__class__.__name__
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not suggest questions: {detail}",
        ) from exc

    return SuggestionsResponse(
        document_id=doc.id,
        suggestions=[SuggestedQuestionPublic(**item) for item in raw],
    )


async def ask(
    session: AsyncSession, *, user: User, payload: AskRequest
) -> AskResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Question is required"
        )

    doc = await document_repo.get_for_user(
        session, document_id=payload.document_id, user_id=user.id
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    if (doc.file_type or "").lower() != "csv":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV Q&A currently supports CSV documents only",
        )
    if not doc.columns_configured_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Review and save columns for this CSV before asking questions.",
        )

    conversation = None
    if payload.conversation_id:
        conversation = await conversation_repo.get_for_user(
            session, conversation_id=payload.conversation_id, user_id=user.id
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )
        if (
            conversation.document_id
            and conversation.document_id != payload.document_id
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Conversation is bound to a different document",
            )

    if conversation is None:
        conversation_id = uuid4()
        conversation = await conversation_repo.create_conversation(
            session,
            conversation_id=conversation_id,
            user_id=user.id,
            document_id=doc.id,
            title=_title_from_question(question),
            thread_id=str(conversation_id),
        )
        # Conversation must exist in DB before the user message FK insert.
        await session.commit()

    # Persist the question next so its created_at precedes the answer.
    await conversation_repo.add_message(
        session,
        conversation=conversation,
        role="user",
        content=question,
    )
    await session.commit()

    asked_questions = await conversation_repo.list_asked_questions(
        session, conversation_id=conversation.id
    )

    csv_bytes = storage_service.download_bytes(doc.storage_path)
    try:
        result = run_csv_qa(
            question=question,
            document_id=doc.id,
            filename=doc.filename,
            profile=build_analysis_profile(doc),
            csv_bytes=csv_bytes,
            column_config=_column_dicts_for_analysis(doc),
            asked_questions=asked_questions,
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        detail = str(exc) or exc.__class__.__name__
        # Surface provider/model misconfig without dumping a raw ASGI 500.
        if "NOT_FOUND" in detail or "no longer available" in detail.lower():
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "LLM model unavailable. Set DEFAULT_LLM_MODEL to a current "
                    "Gemini model (e.g. gemini-3.1-flash-lite) and restart the API."
                ),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Analysis failed: {detail}",
        ) from exc

    answer = (result.get("answer") or "").strip() or "No answer was produced."
    next_question = result.get("next_question")
    meta = {
        "plan_steps": result.get("plan_steps") or [],
        "explorer_code": result.get("explorer_code") or None,
        "query_result": result.get("query_result") or None,
        "charts": result.get("charts") or [],
        "steps": result.get("steps") or [],
        "error": result.get("error") or None,
        "document_id": str(doc.id),
        "filename": doc.filename,
        "next_question": next_question,
    }

    await conversation_repo.add_message(
        session,
        conversation=conversation,
        role="assistant",
        content=answer,
        meta=meta,
    )
    await session.commit()

    steps = [
        AgentStepPublic(
            agent=str(step.get("agent", "")),
            status=str(step.get("status", "")),
            detail=str(step.get("detail", "")),
        )
        for step in (result.get("steps") or [])
    ]

    return AskResponse(
        conversation_id=conversation.id,
        thread_id=conversation.thread_id,
        document_id=doc.id,
        question=question,
        answer=answer,
        plan_steps=list(result.get("plan_steps") or []),
        explorer_code=result.get("explorer_code") or None,
        query_result=result.get("query_result") or None,
        charts=list(result.get("charts") or []),
        steps=steps,
        error=result.get("error") or None,
    )


async def list_conversations(
    session: AsyncSession, *, user: User
) -> list[ConversationPublic]:
    rows = await conversation_repo.list_for_user(session, user.id)
    return [ConversationPublic.model_validate(row) for row in rows]


async def get_conversation(
    session: AsyncSession, *, user: User, conversation_id: UUID
) -> ConversationDetail:
    conversation = await conversation_repo.get_for_user(
        session, conversation_id=conversation_id, user_id=user.id
    )
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return ConversationDetail(
        id=conversation.id,
        document_id=conversation.document_id,
        title=conversation.title,
        thread_id=conversation.thread_id,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[
            ConversationMessagePublic.model_validate(message)
            for message in conversation.messages
        ],
    )
