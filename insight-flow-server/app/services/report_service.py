"""User-owned reports CRUD + chart items."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_read_cache import (
    NS_REPORTS,
    get_model,
    get_model_list,
    invalidate_reports,
    set_model,
    set_model_list,
)
from app.models.user import User
from app.repositories import reports as report_repo
from app.schemas.reports import (
    ReportCreate,
    ReportDetail,
    ReportItemCreate,
    ReportItemPatch,
    ReportItemPublic,
    ReportPublic,
)


def _to_public(report) -> ReportPublic:
    return ReportPublic(
        id=report.id,
        title=report.title,
        created_at=report.created_at,
        updated_at=report.updated_at,
        item_count=len(report.items or []),
    )


def _to_detail(report) -> ReportDetail:
    items = sorted(report.items or [], key=lambda item: item.position)
    return ReportDetail(
        id=report.id,
        title=report.title,
        created_at=report.created_at,
        updated_at=report.updated_at,
        items=[ReportItemPublic.model_validate(item) for item in items],
    )


async def list_reports(session: AsyncSession, *, user: User) -> list[ReportPublic]:
    cached = get_model_list(NS_REPORTS, user.id, ReportPublic)
    if cached is not None:
        return cached
    rows = await report_repo.list_for_user(session, user_id=user.id)
    public = [_to_public(row) for row in rows]
    set_model_list(NS_REPORTS, user.id, public)
    return public


async def create_report(
    session: AsyncSession, *, user: User, payload: ReportCreate
) -> ReportPublic:
    report = await report_repo.create_report(
        session, user_id=user.id, title=payload.title
    )
    await session.commit()
    loaded = await report_repo.get_for_user(
        session, report_id=report.id, user_id=user.id
    )
    assert loaded is not None
    invalidate_reports(user.id, report_id=report.id)
    public = _to_public(loaded)
    set_model(NS_REPORTS, user.id, report.id, _to_detail(loaded))
    return public


async def get_report(
    session: AsyncSession, *, user: User, report_id: UUID
) -> ReportDetail:
    cached = get_model(NS_REPORTS, user.id, report_id, ReportDetail)
    if cached is not None:
        return cached
    report = await report_repo.get_for_user(
        session, report_id=report_id, user_id=user.id
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    detail = _to_detail(report)
    set_model(NS_REPORTS, user.id, report_id, detail)
    return detail


async def delete_report(
    session: AsyncSession, *, user: User, report_id: UUID
) -> None:
    report = await report_repo.get_for_user(
        session, report_id=report_id, user_id=user.id
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    await report_repo.delete_report(session, report=report)
    await session.commit()
    invalidate_reports(user.id, report_id=report_id)


async def add_item(
    session: AsyncSession,
    *,
    user: User,
    report_id: UUID,
    payload: ReportItemCreate,
) -> ReportItemPublic:
    report = await report_repo.get_for_user(
        session, report_id=report_id, user_id=user.id
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    if not isinstance(payload.chart, dict) or not payload.chart.get("type"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="chart must include a type",
        )
    item = await report_repo.add_item(
        session,
        report=report,
        title=payload.title,
        question=payload.question,
        chart=payload.chart,
        explorer_code=payload.explorer_code,
        conversation_id=payload.conversation_id,
        message_id=payload.message_id,
    )
    await session.commit()
    invalidate_reports(user.id, report_id=report_id)
    return ReportItemPublic.model_validate(item)


async def patch_item(
    session: AsyncSession,
    *,
    user: User,
    report_id: UUID,
    item_id: UUID,
    payload: ReportItemPatch,
) -> ReportItemPublic:
    item = await report_repo.get_item_for_user(
        session, report_id=report_id, item_id=item_id, user_id=user.id
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report item not found"
        )
    report = await report_repo.get_for_user(
        session, report_id=report_id, user_id=user.id
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    if payload.show_question is not None:
        item.show_question = payload.show_question
    if payload.title is not None:
        item.title = payload.title.strip()[:255]
    report.updated_at = datetime.now(UTC)
    session.add(item)
    session.add(report)
    await session.commit()
    await session.refresh(item)
    invalidate_reports(user.id, report_id=report_id)
    return ReportItemPublic.model_validate(item)


async def delete_item(
    session: AsyncSession,
    *,
    user: User,
    report_id: UUID,
    item_id: UUID,
) -> None:
    item = await report_repo.get_item_for_user(
        session, report_id=report_id, item_id=item_id, user_id=user.id
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report item not found"
        )
    report = await report_repo.get_for_user(
        session, report_id=report_id, user_id=user.id
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    await report_repo.delete_item(session, report=report, item=item)
    await session.commit()
    invalidate_reports(user.id, report_id=report_id)
