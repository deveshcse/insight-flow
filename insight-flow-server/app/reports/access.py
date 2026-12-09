"""Shared report ownership lookups for the reports service."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.reports import repository as report_repo
from app.reports.models import Report, ReportItem


async def require_report(
    session: AsyncSession, *, report_id: UUID, user_id: UUID
) -> Report:
    report = await report_repo.get_for_user(
        session, report_id=report_id, user_id=user_id
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    return report


async def require_item(
    session: AsyncSession,
    *,
    report_id: UUID,
    item_id: UUID,
    user_id: UUID,
) -> ReportItem:
    item = await report_repo.get_item_for_user(
        session, report_id=report_id, item_id=item_id, user_id=user_id
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report item not found"
        )
    return item
