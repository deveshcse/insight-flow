"""Owner-scoped report helpers for public share tokens."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis.share_service import resolve_share
from app.reports import service as report_service
from app.reports.schemas import (
    ReportCreate,
    ReportItemCreate,
    ReportItemPublic,
    ReportPublic,
)


async def list_shared_reports(
    session: AsyncSession, *, raw_token: str
) -> list[ReportPublic]:
    resolved = await resolve_share(session, raw_token=raw_token)
    return await report_service.list_reports(session, user=resolved.owner)


async def create_shared_report(
    session: AsyncSession, *, raw_token: str, payload: ReportCreate
) -> ReportPublic:
    resolved = await resolve_share(session, raw_token=raw_token)
    return await report_service.create_report(
        session, user=resolved.owner, payload=payload
    )


async def add_shared_report_item(
    session: AsyncSession,
    *,
    raw_token: str,
    report_id: UUID,
    payload: ReportItemCreate,
) -> ReportItemPublic:
    resolved = await resolve_share(session, raw_token=raw_token)
    if payload.conversation_id and payload.conversation_id != resolved.conversation_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="conversation_id must match the shared conversation",
        )
    if payload.conversation_id is None:
        payload = payload.model_copy(
            update={"conversation_id": resolved.conversation_id}
        )
    return await report_service.add_item(
        session,
        user=resolved.owner,
        report_id=report_id,
        payload=payload,
    )
