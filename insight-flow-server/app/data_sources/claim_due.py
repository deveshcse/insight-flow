from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.data_sources.models import ReportSchedule


async def claim_due_schedules(
    session: AsyncSession, *, now: datetime, limit: int = 5
) -> list[ReportSchedule]:
    result = await session.execute(
        select(ReportSchedule)
        .where(
            ReportSchedule.enabled.is_(True),
            ReportSchedule.next_run_at.is_not(None),
            ReportSchedule.next_run_at <= now,
        )
        .options(
            selectinload(ReportSchedule.questions),
            selectinload(ReportSchedule.data_source),
        )
        .order_by(ReportSchedule.next_run_at.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    return list(result.scalars().all())
