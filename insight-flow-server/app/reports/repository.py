"""Report / report_item persistence helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.reports.models import Report, ReportItem


async def list_for_user(session: AsyncSession, *, user_id: UUID) -> list[Report]:
    result = await session.execute(
        select(Report)
        .options(selectinload(Report.items))
        .where(Report.user_id == user_id)
        .order_by(Report.updated_at.desc())
    )
    return list(result.scalars().all())


async def get_for_user(
    session: AsyncSession, *, report_id: UUID, user_id: UUID
) -> Report | None:
    result = await session.execute(
        select(Report)
        .options(selectinload(Report.items))
        .where(Report.id == report_id, Report.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def create_report(
    session: AsyncSession, *, user_id: UUID, title: str
) -> Report:
    report = Report(id=uuid4(), user_id=user_id, title=title.strip()[:255])
    session.add(report)
    await session.flush()
    return report


async def delete_report(session: AsyncSession, *, report: Report) -> None:
    await session.delete(report)
    await session.flush()


async def next_item_position(session: AsyncSession, *, report_id: UUID) -> int:
    result = await session.execute(
        select(func.coalesce(func.max(ReportItem.position), -1)).where(
            ReportItem.report_id == report_id
        )
    )
    return int(result.scalar_one()) + 1


async def add_item(
    session: AsyncSession,
    *,
    report: Report,
    title: str,
    question: str | None,
    chart: dict[str, Any],
    explorer_code: str | None = None,
    conversation_id: UUID | None = None,
    message_id: UUID | None = None,
) -> ReportItem:
    position = await next_item_position(session, report_id=report.id)
    code = (explorer_code or "").strip() or None
    item = ReportItem(
        id=uuid4(),
        report_id=report.id,
        position=position,
        title=title.strip()[:255],
        question=(question or "").strip() or None,
        show_question=False,
        chart=chart,
        explorer_code=code,
        conversation_id=conversation_id,
        message_id=message_id,
    )
    report.updated_at = datetime.now(UTC)
    session.add(item)
    session.add(report)
    await session.flush()
    return item


async def get_item_for_user(
    session: AsyncSession,
    *,
    report_id: UUID,
    item_id: UUID,
    user_id: UUID,
) -> ReportItem | None:
    result = await session.execute(
        select(ReportItem)
        .join(Report, ReportItem.report_id == Report.id)
        .where(
            ReportItem.id == item_id,
            ReportItem.report_id == report_id,
            Report.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def delete_item(session: AsyncSession, *, report: Report, item: ReportItem) -> None:
    await session.delete(item)
    report.updated_at = datetime.now(UTC)
    session.add(report)
    await session.flush()
