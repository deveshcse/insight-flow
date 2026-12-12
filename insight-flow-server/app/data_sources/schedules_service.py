"""Report schedule CRUD for a data source."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.data_sources import repository as repo
from app.data_sources.models import ReportSchedule
from app.data_sources.schedule_time import compute_next_run_at
from app.data_sources.schemas import (
    ReportScheduleCreate,
    ReportSchedulePublic,
    ReportScheduleRunPublic,
    ReportScheduleUpdate,
    ScheduleQuestionPublic,
)
from app.data_sources.service import _owned as owned_data_source


def _public(schedule: ReportSchedule) -> ReportSchedulePublic:
    return ReportSchedulePublic(
        id=schedule.id,
        data_source_id=schedule.data_source_id,
        name=schedule.name,
        frequency=schedule.frequency,
        time_utc=schedule.time_utc,
        weekday=schedule.weekday,
        day_of_month=schedule.day_of_month,
        enabled=schedule.enabled,
        next_run_at=schedule.next_run_at,
        last_run_at=schedule.last_run_at,
        created_at=schedule.created_at,
        updated_at=schedule.updated_at,
        questions=[
            ScheduleQuestionPublic.model_validate(q)
            for q in sorted(schedule.questions, key=lambda item: item.position)
        ],
    )


def _validate_frequency_fields(payload: ReportScheduleCreate | ReportScheduleUpdate) -> None:
    frequency = getattr(payload, "frequency", None)
    if frequency == "weekly" and payload.weekday is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="weekday (0=Mon … 6=Sun) is required for weekly schedules",
        )
    if frequency == "monthly" and payload.day_of_month is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="day_of_month (1–28) is required for monthly schedules",
        )


async def create_schedule(
    session: AsyncSession,
    *,
    user: User,
    data_source_id: UUID,
    payload: ReportScheduleCreate,
) -> ReportSchedulePublic:
    await owned_data_source(session, user=user, data_source_id=data_source_id)
    _validate_frequency_fields(payload)
    next_run = compute_next_run_at(
        frequency=payload.frequency,
        time_utc=payload.time_utc,
        weekday=payload.weekday,
        day_of_month=payload.day_of_month,
    )
    schedule = await repo.create_schedule(
        session,
        user_id=user.id,
        data_source_id=data_source_id,
        name=payload.name.strip(),
        frequency=payload.frequency,
        time_utc=payload.time_utc,
        weekday=payload.weekday,
        day_of_month=payload.day_of_month,
        enabled=payload.enabled,
        next_run_at=next_run if payload.enabled else None,
        questions=[q.question.strip() for q in payload.questions],
    )
    await session.commit()
    loaded = await repo.get_schedule_for_user(
        session, schedule_id=schedule.id, user_id=user.id
    )
    return _public(loaded)  # type: ignore[arg-type]


async def list_schedules(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> list[ReportSchedulePublic]:
    await owned_data_source(session, user=user, data_source_id=data_source_id)
    rows = await repo.list_schedules_for_source(
        session, data_source_id=data_source_id, user_id=user.id
    )
    return [_public(row) for row in rows]


async def get_schedule(
    session: AsyncSession, *, user: User, schedule_id: UUID
) -> ReportSchedulePublic:
    schedule = await _owned_schedule(session, user=user, schedule_id=schedule_id)
    return _public(schedule)


async def update_schedule(
    session: AsyncSession,
    *,
    user: User,
    schedule_id: UUID,
    payload: ReportScheduleUpdate,
) -> ReportSchedulePublic:
    schedule = await _owned_schedule(session, user=user, schedule_id=schedule_id)
    data = payload.model_dump(exclude_unset=True)
    questions = data.pop("questions", None)
    if "frequency" in data or "time_utc" in data or "weekday" in data or "day_of_month" in data:
        merged = ReportScheduleUpdate(
            frequency=data.get("frequency", schedule.frequency),
            time_utc=data.get("time_utc", schedule.time_utc),
            weekday=data.get("weekday", schedule.weekday),
            day_of_month=data.get("day_of_month", schedule.day_of_month),
        )
        _validate_frequency_fields(merged)
    for key, value in data.items():
        setattr(schedule, key, value.strip() if isinstance(value, str) else value)
    if questions is not None:
        await repo.replace_schedule_questions(
            session,
            schedule,
            [str(item["question"]).strip() for item in questions],
        )
    enabled = schedule.enabled
    schedule.next_run_at = (
        compute_next_run_at(
            frequency=schedule.frequency,
            time_utc=schedule.time_utc,
            weekday=schedule.weekday,
            day_of_month=schedule.day_of_month,
        )
        if enabled
        else None
    )
    session.add(schedule)
    await session.commit()
    loaded = await repo.get_schedule_for_user(
        session, schedule_id=schedule.id, user_id=user.id
    )
    return _public(loaded)  # type: ignore[arg-type]


async def delete_schedule(
    session: AsyncSession, *, user: User, schedule_id: UUID
) -> None:
    schedule = await _owned_schedule(session, user=user, schedule_id=schedule_id)
    await session.delete(schedule)
    await session.commit()


async def list_runs(
    session: AsyncSession, *, user: User, schedule_id: UUID
) -> list[ReportScheduleRunPublic]:
    await _owned_schedule(session, user=user, schedule_id=schedule_id)
    rows = await repo.list_runs(session, schedule_id=schedule_id)
    return [ReportScheduleRunPublic.model_validate(row) for row in rows]


async def _owned_schedule(
    session: AsyncSession, *, user: User, schedule_id: UUID
) -> ReportSchedule:
    schedule = await repo.get_schedule_for_user(
        session, schedule_id=schedule_id, user_id=user.id
    )
    if schedule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found"
        )
    return schedule
