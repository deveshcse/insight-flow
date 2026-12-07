"""Owner-scoped document helpers for public share tokens (upload + column review)."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis import repository as conversation_repo
from app.analysis.share_repository import load_conversation_detail
from app.analysis.share_service import ResolvedShare, resolve_share
from app.documents import service as document_service
from app.documents.schemas import (
    DocumentPublic,
    PrepareColumnsResponse,
    SaveColumnsRequest,
)


async def _resolve_ask_share(
    session: AsyncSession, *, raw_token: str
) -> ResolvedShare:
    resolved = await resolve_share(session, raw_token=raw_token)
    if not resolved.allow_ask:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This shared conversation is view-only",
        )
    return resolved


def _require_attached_document(
    resolved: ResolvedShare, *, document_id: UUID
) -> None:
    if document_id not in set(resolved.attached_document_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Not found"
        )


async def list_shared_documents(
    session: AsyncSession, *, raw_token: str
) -> list[DocumentPublic]:
    resolved = await _resolve_ask_share(session, raw_token=raw_token)
    docs: list[DocumentPublic] = []
    for document_id in resolved.attached_document_ids:
        docs.append(
            await document_service.get_document(
                session, user=resolved.owner, document_id=document_id
            )
        )
    return docs


async def get_shared_document(
    session: AsyncSession, *, raw_token: str, document_id: UUID
) -> DocumentPublic:
    resolved = await _resolve_ask_share(session, raw_token=raw_token)
    _require_attached_document(resolved, document_id=document_id)
    return await document_service.get_document(
        session, user=resolved.owner, document_id=document_id
    )


async def upload_shared_document(
    session: AsyncSession, *, raw_token: str, file: UploadFile
) -> DocumentPublic:
    resolved = await _resolve_ask_share(session, raw_token=raw_token)
    conversation = await load_conversation_detail(
        session, conversation_id=resolved.conversation_id
    )
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Not found"
        )

    public = await document_service.upload_document(
        session, user=resolved.owner, file=file
    )
    await conversation_repo.ensure_documents_attached(
        session,
        conversation=conversation,
        document_ids=[public.id],
    )
    await conversation_repo.set_last_active_document(
        session, conversation=conversation, document_id=public.id
    )
    await session.commit()
    return public


async def prepare_shared_columns(
    session: AsyncSession, *, raw_token: str, document_id: UUID
) -> PrepareColumnsResponse:
    resolved = await _resolve_ask_share(session, raw_token=raw_token)
    _require_attached_document(resolved, document_id=document_id)
    return await document_service.prepare_columns(
        session, user=resolved.owner, document_id=document_id
    )


async def save_shared_columns(
    session: AsyncSession,
    *,
    raw_token: str,
    document_id: UUID,
    payload: SaveColumnsRequest,
) -> DocumentPublic:
    resolved = await _resolve_ask_share(session, raw_token=raw_token)
    _require_attached_document(resolved, document_id=document_id)
    return await document_service.save_columns(
        session,
        user=resolved.owner,
        document_id=document_id,
        payload=payload,
    )
