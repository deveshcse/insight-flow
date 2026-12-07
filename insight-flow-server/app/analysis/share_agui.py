"""AG-UI entry for shared conversations (no Bearer; token in path)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

from ag_ui.core.types import RunAgentInput
from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis.agui import stream_agui_run
from app.analysis.agui.parse import forwarded_props, parse_document_ids
from app.analysis.share_service import resolve_share


def _clamp_document_ids(
    requested: list[UUID], allowed: list[UUID]
) -> list[UUID]:
    allowed_set = set(allowed)
    clamped = [doc_id for doc_id in requested if doc_id in allowed_set]
    if clamped:
        return clamped
    return list(allowed)


def _with_share_props(
    input_data: RunAgentInput,
    *,
    conversation_id: UUID,
    document_ids: list[UUID],
) -> RunAgentInput:
    props = dict(forwarded_props(input_data) or {})
    props["conversation_id"] = str(conversation_id)
    props["document_ids"] = [str(doc_id) for doc_id in document_ids]
    props["document_id"] = str(document_ids[0]) if document_ids else None
    return input_data.model_copy(update={"forwarded_props": props})


async def stream_shared_agui_run(
    session: AsyncSession,
    *,
    raw_token: str,
    input_data: RunAgentInput,
    accept: str | None,
    request: Request | None = None,
) -> AsyncIterator[str]:
    resolved = await resolve_share(session, raw_token=raw_token)
    if not resolved.allow_ask:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This shared conversation is view-only",
        )
    if not resolved.attached_document_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Shared conversation has no attached documents",
        )

    props = forwarded_props(input_data)
    requested = parse_document_ids(props)
    document_ids = _clamp_document_ids(
        requested, resolved.attached_document_ids
    )
    if not document_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No shared documents available for this ask",
        )

    patched = _with_share_props(
        input_data,
        conversation_id=resolved.conversation_id,
        document_ids=document_ids,
    )
    async for chunk in stream_agui_run(
        session,
        user=resolved.owner,
        input_data=patched,
        accept=accept,
        request=request,
    ):
        yield chunk
