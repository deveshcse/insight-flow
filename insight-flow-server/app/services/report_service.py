"""User-owned reports CRUD + chart items."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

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
    rows = await report_repo.list_for_user(session, user_id=user.id)
    return [_to_public(row) for row in rows]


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
    return _to_public(loaded)


async def get_report(
    session: AsyncSession, *, user: User, report_id: UUID
) -> ReportDetail:
    report = await report_repo.get_for_user(
        session, report_id=report_id, user_id=user.id
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )
    return _to_detail(report)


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
