from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.data_sources.models import (
    DataSource,
    ReportSchedule,
    ReportScheduleQuestion,
    ReportScheduleRun,
)


async def create_data_source(
    session: AsyncSession,
    *,
    user_id: UUID,
    name: str,
    engine: str,
    host: str,
    port: int,
    database_name: str,
    username: str,
    password_ciphertext: str,
    ssl_mode: str,
) -> DataSource:
    row = DataSource(
        user_id=user_id,
        name=name,
        engine=engine,
        host=host,
        port=port,
        database_name=database_name,
        username=username,
        password_ciphertext=password_ciphertext,
        ssl_mode=ssl_mode,
    )
    session.add(row)
    await session.flush()
    return row


async def list_for_user(session: AsyncSession, user_id: UUID) -> list[DataSource]:
    result = await session.execute(
        select(DataSource)
        .where(DataSource.user_id == user_id)
        .order_by(DataSource.created_at.desc())
    )
    return list(result.scalars().all())


async def get_for_user(
    session: AsyncSession, *, data_source_id: UUID, user_id: UUID
) -> DataSource | None:
    result = await session.execute(
        select(DataSource).where(
            DataSource.id == data_source_id,
            DataSource.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def delete_data_source(session: AsyncSession, row: DataSource) -> None:
    await session.delete(row)
    await session.flush()


async def create_schedule(
    session: AsyncSession,
    *,
    user_id: UUID,
    data_source_id: UUID,
    name: str,
    frequency: str,
    time_utc: str,
    weekday: int | None,
    day_of_month: int | None,
    enabled: bool,
    next_run_at: datetime | None,
    questions: list[str],
) -> ReportSchedule:
    schedule = ReportSchedule(
        user_id=user_id,
        data_source_id=data_source_id,
        name=name,
        frequency=frequency,
        time_utc=time_utc,
        weekday=weekday,
        day_of_month=day_of_month,
        enabled=enabled,
        next_run_at=next_run_at,
    )
    session.add(schedule)
    await session.flush()
    for index, question in enumerate(questions):
        session.add(
            ReportScheduleQuestion(
                schedule_id=schedule.id,
                position=index,
                question=question,
            )
        )
    await session.flush()
    return await get_schedule_for_user(
        session, schedule_id=schedule.id, user_id=user_id
    )  # type: ignore[return-value]


async def get_schedule_for_user(
    session: AsyncSession, *, schedule_id: UUID, user_id: UUID
) -> ReportSchedule | None:
    result = await session.execute(
        select(ReportSchedule)
        .where(
            ReportSchedule.id == schedule_id,
            ReportSchedule.user_id == user_id,
        )
        .options(
            selectinload(ReportSchedule.questions),
            selectinload(ReportSchedule.data_source),
        )
    )
    return result.scalar_one_or_none()


async def list_schedules_for_source(
    session: AsyncSession, *, data_source_id: UUID, user_id: UUID
) -> list[ReportSchedule]:
    result = await session.execute(
        select(ReportSchedule)
        .where(
            ReportSchedule.data_source_id == data_source_id,
            ReportSchedule.user_id == user_id,
        )
        .options(selectinload(ReportSchedule.questions))
        .order_by(ReportSchedule.created_at.desc())
    )
    return list(result.scalars().all())


async def replace_schedule_questions(
    session: AsyncSession, schedule: ReportSchedule, questions: list[str]
) -> None:
    for existing in list(schedule.questions):
        await session.delete(existing)
    await session.flush()
    for index, question in enumerate(questions):
        session.add(
            ReportScheduleQuestion(
                schedule_id=schedule.id,
                position=index,
                question=question,
            )
        )
    await session.flush()


async def create_run(
    session: AsyncSession, *, schedule_id: UUID
) -> ReportScheduleRun:
    run = ReportScheduleRun(schedule_id=schedule_id, status="running")
    session.add(run)
    await session.flush()
    return run


async def list_runs(
    session: AsyncSession, *, schedule_id: UUID, limit: int = 20
) -> list[ReportScheduleRun]:
    result = await session.execute(
        select(ReportScheduleRun)
        .where(ReportScheduleRun.schedule_id == schedule_id)
        .order_by(ReportScheduleRun.started_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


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
