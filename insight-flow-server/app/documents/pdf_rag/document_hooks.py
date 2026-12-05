"""PDF upload / reindex hooks used by document_service."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_read_cache import NS_DOCUMENTS, invalidate_documents, set_model
from app.auth.models import User
from app.documents import repository as document_repo
from app.documents.schemas import DocumentPublic
from app.documents.pdf_rag.profile import initial_pdf_profile


def schedule_pdf_index(*, document_id: UUID, user_id: UUID) -> None:
    from app.documents.pdf_rag.ingest import run_index_pdf_task

    asyncio.create_task(
        run_index_pdf_task(document_id=document_id, user_id=user_id)
    )


async def reindex_pdf_document(
    session: AsyncSession,
    *,
    user: User,
    document_id: UUID,
    to_public,
) -> DocumentPublic:
    from app.documents.pdf_rag.ingest import index_owned_pdf

    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user.id
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if (doc.file_type or "").lower() != "pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Re-index is only supported for PDF documents",
        )
    await index_owned_pdf(session, document_id=doc.id, user_id=user.id)
    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user.id
    )
    assert doc is not None
    invalidate_documents(user.id, document_id=document_id)
    public = to_public(doc)
    set_model(NS_DOCUMENTS, user.id, document_id, public)
    return public


def pdf_upload_profile_fields(
    file_type: str,
) -> tuple[dict[str, Any] | None, datetime | None]:
    if file_type != "pdf":
        return None, None
    return initial_pdf_profile(), datetime.now(UTC)
