"""Helpers for multi-document conversation attachments."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.document import Document
from app.models.user import User
from app.repositories import conversations as conversation_repo
from app.repositories import documents as document_repo
from app.schemas.analysis import ConversationDocumentPublic
from app.services import storage_service
from app.services.document_service import (
    _column_dicts_for_analysis,
    build_analysis_profile,
)
from app.agents.frames import CsvFrameInput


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
            )
        )
    return docs


async def load_csv_docs_for_user(
    session: AsyncSession,
    *,
    user: User,
    document_ids: list[UUID],
) -> list[Document]:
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
        if (doc.file_type or "").lower() != "csv":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV Q&A currently supports CSV documents only",
            )
        if not doc.columns_configured_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Review and save columns for {doc.filename} "
                    "before asking questions."
                ),
            )
        docs.append(doc)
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
