"""REST ask path for PDF RAG (mirrors AG-UI pdf_rag_path without SSE)."""

from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_read_cache import invalidate_conversations
from app.llm.runtime import llm_override_scope
from app.llm.user_credentials import resolve_user_llm_credentials
from app.documents.models import Document
from app.auth.models import User
from app.repositories import conversations as conversation_repo
from app.schemas.analysis import AgentStepPublic, AskResponse
from app.services.conversation_docs import attach_and_set_active
from app.documents.pdf_rag.answer import citations_from_chunks, iter_pdf_rag_answer
from app.documents.pdf_rag.query_rewrite import (
    load_recent_chat_history,
    rewrite_followup_query,
)
from app.documents.pdf_rag.retrieve import retrieve_chunks


def _title_from_question(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 80:
        return cleaned
    return f"{cleaned[:77]}..."


async def ask_pdf_documents(
    session: AsyncSession,
    *,
    user: User,
    question: str,
    docs: list[Document],
    conversation_id: UUID | None,
) -> AskResponse:
    primary = docs[0]
    conversation = None
    if conversation_id:
        conversation = await conversation_repo.get_for_user(
            session, conversation_id=conversation_id, user_id=user.id
        )
        if not conversation:
            from fastapi import HTTPException, status

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )

    if conversation is None:
        new_id = uuid4()
        conversation = await conversation_repo.create_conversation(
            session,
            conversation_id=new_id,
            user_id=user.id,
            document_id=primary.id,
            title=_title_from_question(question),
            thread_id=str(new_id),
        )
        await session.commit()

    await attach_and_set_active(session, conversation=conversation, docs=docs)
    await session.commit()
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

    chat_history = await load_recent_chat_history(
        session,
        conversation_id=conversation.id,
        exclude_latest_user_text=question,
    )
    api_key, extras, keys_by_provider = await resolve_user_llm_credentials(
        session, user_id=user.id, provider=None
    )
    with llm_override_scope(
        None,
        None,
        api_key=api_key,
        extras=extras,
        keys_by_provider=keys_by_provider,
    ):
        retrieval_query = rewrite_followup_query(question, chat_history)

    hits = await retrieve_chunks(
        session,
        user_id=user.id,
        document_ids=[d.id for d in docs],
        question=retrieval_query,
    )
    filename_by_id = {str(d.id): d.filename for d in docs}
    citations = citations_from_chunks(hits, filename_by_id=filename_by_id)

    with llm_override_scope(
        None,
        None,
        api_key=api_key,
        extras=extras,
        keys_by_provider=keys_by_provider,
    ):
        if not hits:
            answer = (
                "I could not find relevant passages in the attached PDF(s). "
                "Try rephrasing, or confirm the document has a text layer."
            )
        else:
            answer = "".join(
                iter_pdf_rag_answer(
                    question=question,
                    chunks=hits,
                    filename_by_id=filename_by_id,
                    chat_history=chat_history,
                )
            ).strip() or "No answer was produced."

    used_documents = [
        {
            "document_id": c["document_id"],
            "filename": c.get("filename"),
            "page": c.get("page"),
            "heading_path": c.get("heading_path"),
        }
        for c in citations
    ]
    steps = [
        {
            "agent": "data_prep",
            "status": "completed",
            "detail": f"Retrieved {len(hits)} excerpt(s)",
        },
        {
            "agent": "synthesizer",
            "status": "completed",
            "detail": f"PDF RAG · {len(citations)} citation(s)",
        },
    ]
    meta = {
        "plan_steps": [],
        "explorer_code": None,
        "query_result": None,
        "charts": [],
        "steps": steps,
        "error": None,
        "document_id": str(primary.id),
        "document_ids": [str(d.id) for d in docs],
        "filename": primary.filename,
        "filenames": [d.filename for d in docs],
        "used_documents": used_documents,
        "next_question": None,
        "pdf_citations": citations,
        "critic_notes": "pdf_rag",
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

    return AskResponse(
        conversation_id=conversation.id,
        thread_id=conversation.thread_id,
        document_id=primary.id,
        document_ids=[d.id for d in docs],
        question=question,
        answer=answer,
        plan_steps=[],
        explorer_code=None,
        query_result=None,
        charts=[],
        steps=[AgentStepPublic(**step) for step in steps],
        used_documents=used_documents,
        error=None,
    )
