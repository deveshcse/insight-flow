"""User-owned reports CRUD + chart items."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.core.api_read_cache import (
    NS_REPORTS,
    get_model,
    get_model_list,
    invalidate_reports,
    set_model,
    set_model_list,
)
from app.reports import repository as report_repo
from app.reports.access import require_item, require_report
from app.reports.schemas import (
    ReportCreate,
    ReportDetail,
    ReportItemCreate,
    ReportItemPatch,
    ReportItemPublic,
    ReportPublic,
)
from app.reports.serializers import to_detail, to_public


async def list_reports(session: AsyncSession, *, user: User) -> list[ReportPublic]:
    cached = get_model_list(NS_REPORTS, user.id, ReportPublic)
    if cached is not None:
        return cached
    rows = await report_repo.list_for_user(session, user_id=user.id)
    public = [to_public(row) for row in rows]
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
    public = to_public(loaded)
    set_model(NS_REPORTS, user.id, report.id, to_detail(loaded))
    return public


async def get_report(
    session: AsyncSession, *, user: User, report_id: UUID
) -> ReportDetail:
    cached = get_model(NS_REPORTS, user.id, report_id, ReportDetail)
    if cached is not None:
        return cached
    report = await require_report(session, report_id=report_id, user_id=user.id)
    detail = to_detail(report)
    set_model(NS_REPORTS, user.id, report_id, detail)
    return detail


async def delete_report(
    session: AsyncSession, *, user: User, report_id: UUID
) -> None:
    report = await require_report(session, report_id=report_id, user_id=user.id)
    await report_repo.delete_report(session, report=report)
    await session.commit()
    invalidate_reports(user.id, report_id=report_id)


def _resolve_chart_id(payload: ReportItemCreate) -> str | None:
    chart_id = (payload.chart_id or "").strip() or None
    if chart_id:
        return chart_id
    if isinstance(payload.chart, dict):
        return str(payload.chart.get("id") or "").strip() or None
    return None


async def add_item(
    session: AsyncSession,
    *,
    user: User,
    report_id: UUID,
    payload: ReportItemCreate,
) -> ReportItemPublic:
    report = await require_report(session, report_id=report_id, user_id=user.id)
    if not isinstance(payload.chart, dict) or not payload.chart.get("type"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="chart must include a type",
        )
    chart_id = _resolve_chart_id(payload)
    if payload.message_id and chart_id:
        existing = await report_repo.find_item_by_message_chart(
            session,
            report_id=report_id,
            message_id=payload.message_id,
            chart_id=chart_id,
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Chart already in this report",
            )
    item = await report_repo.add_item(
        session,
        report=report,
        title=payload.title,
        question=payload.question,
        chart=payload.chart,
        chart_id=chart_id,
        document_id=payload.document_id,
        document_name=payload.document_name,
        data_source_id=payload.data_source_id,
        data_source_name=payload.data_source_name,
        answer_markdown=payload.answer_markdown,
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
    item = await require_item(
        session, report_id=report_id, item_id=item_id, user_id=user.id
    )
    report = await require_report(session, report_id=report_id, user_id=user.id)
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
    item = await require_item(
        session, report_id=report_id, item_id=item_id, user_id=user.id
    )
    report = await require_report(session, report_id=report_id, user_id=user.id)
    await report_repo.delete_item(session, report=report, item=item)
    await session.commit()
    invalidate_reports(user.id, report_id=report_id)
