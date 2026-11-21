"""Run authenticated CSV Q&A through LangGraph and persist the thread."""

from __future__ import annotations

from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import run_csv_qa
from app.agents.suggestions import suggest_starter_questions
from app.core.api_read_cache import (
    NS_CONVERSATIONS,
    get_model,
    get_model_list,
    invalidate_conversations,
    set_model,
    set_model_list,
)
from app.llm.runtime import llm_override_scope
from app.llm.user_credentials import resolve_user_llm_credentials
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
from app.services.conversation_docs import (
    attach_and_set_active,
    conversation_documents_public,
    docs_to_frame_inputs,
    load_ask_docs_for_user,
)
from app.services.document_service import build_analysis_profile
from app.services.pdf_rag.ask_rest import ask_pdf_documents


def _title_from_question(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 80:
        return cleaned
    return f"{cleaned[:77]}..."


def _conversation_public(row) -> ConversationPublic:
    return ConversationPublic(
        id=row.id,
        document_id=row.document_id,
        title=row.title,
        thread_id=row.thread_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
        documents=conversation_documents_public(row),
    )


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

    api_key, extras, keys_by_provider = await resolve_user_llm_credentials(
        session, user_id=user.id, provider=None
    )
    try:
        with llm_override_scope(
            None,
            None,
            api_key=api_key,
            extras=extras,
            keys_by_provider=keys_by_provider,
        ):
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

    ask_mode, docs = await load_ask_docs_for_user(
        session, user=user, document_ids=payload.document_ids
    )
    if ask_mode == "pdf":
        return await ask_pdf_documents(
            session,
            user=user,
            question=question,
            docs=docs,
            conversation_id=payload.conversation_id,
        )
    primary = docs[0]

    conversation = None
    if payload.conversation_id:
        conversation = await conversation_repo.get_for_user(
            session, conversation_id=payload.conversation_id, user_id=user.id
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )

    if conversation is None:
        conversation_id = uuid4()
        conversation = await conversation_repo.create_conversation(
            session,
            conversation_id=conversation_id,
            user_id=user.id,
            document_id=primary.id,
            title=_title_from_question(question),
            thread_id=str(conversation_id),
        )
        await session.commit()

    await attach_and_set_active(session, conversation=conversation, docs=docs)
    await session.commit()

    # Persist the question next so its created_at precedes the answer.
    await conversation_repo.add_message(
        session,
        conversation=conversation,
        role="user",
        content=question,
        meta={
            "document_ids": [str(d.id) for d in docs],
            "filenames": [d.filename for d in docs],
        },
    )
    await session.commit()

    asked_questions = await conversation_repo.list_asked_questions(
        session, conversation_id=conversation.id
    )

    api_key, extras, keys_by_provider = await resolve_user_llm_credentials(
        session, user_id=user.id, provider=None
    )
    try:
        with llm_override_scope(
            None,
            None,
            api_key=api_key,
            extras=extras,
            keys_by_provider=keys_by_provider,
        ):
            result = run_csv_qa(
                question=question,
                frames=docs_to_frame_inputs(docs),
                asked_questions=asked_questions,
                thread_id=conversation.thread_id,
            )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        detail = str(exc) or exc.__class__.__name__
        if "NOT_FOUND" in detail or "no longer available" in detail.lower():
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "LLM model unavailable. Set DEFAULT_LLM_MODEL to a current "
                    "Gemini model (e.g. gemini-3.5-flash-lite) and restart the API."
                ),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Analysis failed: {detail}",
        ) from exc

    answer = (result.get("answer") or "").strip() or "No answer was produced."
    next_question = result.get("next_question")
    used_documents = list(result.get("used_documents") or [])
    meta = {
        "plan_steps": result.get("plan_steps") or [],
        "explorer_code": result.get("explorer_code") or None,
        "query_result": result.get("query_result") or None,
        "charts": result.get("charts") or [],
        "steps": result.get("steps") or [],
        "error": result.get("error") or None,
        "document_id": str(primary.id),
        "document_ids": [str(d.id) for d in docs],
        "filename": primary.filename,
        "filenames": [d.filename for d in docs],
        "used_documents": used_documents,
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
    invalidate_conversations(user.id, conversation_id=conversation.id)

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
        document_id=primary.id,
        document_ids=[d.id for d in docs],
        question=question,
        answer=answer,
        plan_steps=list(result.get("plan_steps") or []),
        explorer_code=result.get("explorer_code") or None,
        query_result=result.get("query_result") or None,
        charts=list(result.get("charts") or []),
        steps=steps,
        used_documents=used_documents,
        error=result.get("error") or None,
    )


async def list_conversations(
    session: AsyncSession, *, user: User
) -> list[ConversationPublic]:
    cached = get_model_list(NS_CONVERSATIONS, user.id, ConversationPublic)
    if cached is not None:
        return cached
    rows = await conversation_repo.list_for_user(session, user.id)
    public = [_conversation_public(row) for row in rows]
    set_model_list(NS_CONVERSATIONS, user.id, public)
    return public


async def get_conversation(
    session: AsyncSession, *, user: User, conversation_id: UUID
) -> ConversationDetail:
    cached = get_model(
        NS_CONVERSATIONS, user.id, conversation_id, ConversationDetail
    )
    if cached is not None:
        return cached
    conversation = await conversation_repo.get_for_user(
        session, conversation_id=conversation_id, user_id=user.id
    )
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    detail = ConversationDetail(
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
    set_model(NS_CONVERSATIONS, user.id, conversation_id, detail)
    return detail
