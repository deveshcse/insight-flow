"""Helpers for multi-document conversation attachments."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.frames import CsvFrameInput
from app.analysis.models import Conversation
from app.documents.models import Document
from app.auth.models import User
from app.analysis import repository as conversation_repo
from app.documents import repository as document_repo
from app.analysis.schemas import ConversationDocumentPublic
from app.documents import storage as storage_service
from app.documents.service import (
    _column_dicts_for_analysis,
    build_analysis_profile,
)

AskMode = Literal["csv", "pdf"]


def conversation_documents_public(
    conversation: Conversation,
) -> list[ConversationDocumentPublic]:
    links = getattr(conversation, "document_links", None) or []
    docs: list[ConversationDocumentPublic] = []
    for link in links:
        doc = getattr(link, "document", None)
        if doc is None:
            continue
        docs.append(
            ConversationDocumentPublic(
                id=doc.id,
                filename=doc.filename,
                file_type=doc.file_type,
                columns_configured_at=doc.columns_configured_at,
                rag_status=_rag_status(doc),
            )
        )
    return docs


def _rag_status(doc: Document) -> str | None:
    profile = doc.profile if isinstance(doc.profile, dict) else {}
    status_value = profile.get("rag_status")
    return str(status_value) if status_value else None


def is_pdf_rag_ready(doc: Document) -> bool:
    return (doc.file_type or "").lower() == "pdf" and _rag_status(doc) == "ready"


async def load_ask_docs_for_user(
    session: AsyncSession,
    *,
    user: User,
    document_ids: list[UUID],
) -> tuple[AskMode, list[Document]]:
    """Load owned docs for an ask. Mode is csv or pdf (no mix in v1)."""
    if not document_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="document_ids is required",
        )
    docs: list[Document] = []
    for document_id in document_ids:
        doc = await document_repo.get_for_user(
            session, document_id=document_id, user_id=user.id
        )
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Not found"
            )
        docs.append(doc)

    types = {(d.file_type or "").lower() for d in docs}
    if types == {"csv"}:
        for doc in docs:
            if not doc.columns_configured_at:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Review and save columns for {doc.filename} "
                        "before asking questions."
                    ),
                )
        return "csv", docs
    if types == {"pdf"}:
        for doc in docs:
            status_value = _rag_status(doc)
            if status_value == "indexing":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{doc.filename} is still indexing. Try again shortly.",
                )
            if status_value == "needs_ocr":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"{doc.filename} still has no extractable text "
                        "(OCR unavailable or failed). Reindex after setting "
                        "GOOGLE_API_KEY, or upload a text-based PDF."
                    ),
                )
            if status_value != "ready":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"{doc.filename} is not ready for Q&A "
                        f"(status: {status_value or 'unknown'})."
                    ),
                )
        return "pdf", docs
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=(
            "Attach either CSV files or PDF files for one question — "
            "mixing types is not supported yet."
        ),
    )


async def load_csv_docs_for_user(
    session: AsyncSession,
    *,
    user: User,
    document_ids: list[UUID],
) -> list[Document]:
    mode, docs = await load_ask_docs_for_user(
        session, user=user, document_ids=document_ids
    )
    if mode != "csv":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV Q&A currently supports CSV documents only",
        )
    return docs


async def attach_and_set_active(
    session: AsyncSession,
    *,
    conversation: Conversation,
    docs: list[Document],
) -> None:
    await conversation_repo.ensure_documents_attached(
        session,
        conversation=conversation,
        document_ids=[doc.id for doc in docs],
    )
    if docs:
        await conversation_repo.set_last_active_document(
            session, conversation=conversation, document_id=docs[0].id
        )


def docs_to_frame_inputs(docs: list[Document]) -> list[CsvFrameInput]:
    frames: list[CsvFrameInput] = []
    for doc in docs:
        frames.append(
            CsvFrameInput(
                document_id=doc.id,
                filename=doc.filename,
                csv_bytes=storage_service.download_bytes(doc.storage_path),
                profile=build_analysis_profile(doc),
                column_config=_column_dicts_for_analysis(doc),
            )
        )
    return frames
