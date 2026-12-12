from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.core.dependencies import get_current_user
from app.data_sources import repository as repo
from app.data_sources import schedules_service
from app.data_sources.runner import run_schedule
from app.data_sources.schemas import (
    ReportScheduleCreate,
    ReportSchedulePublic,
    ReportScheduleRunPublic,
    ReportScheduleUpdate,
)
from app.db.session import get_db

router = APIRouter(tags=["data-sources"])


@router.post(
    "/{data_source_id}/schedules",
    response_model=ReportSchedulePublic,
    status_code=status.HTTP_201_CREATED,
)
async def create_schedule(
    data_source_id: UUID,
    payload: ReportScheduleCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportSchedulePublic:
    return await schedules_service.create_schedule(
        session,
        user=current_user,
        data_source_id=data_source_id,
        payload=payload,
    )


@router.get(
    "/{data_source_id}/schedules",
    response_model=list[ReportSchedulePublic],
)
async def list_schedules(
    data_source_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReportSchedulePublic]:
    return await schedules_service.list_schedules(
        session, user=current_user, data_source_id=data_source_id
    )


@router.get("/schedules/{schedule_id}", response_model=ReportSchedulePublic)
async def get_schedule(
    schedule_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportSchedulePublic:
    return await schedules_service.get_schedule(
        session, user=current_user, schedule_id=schedule_id
    )


@router.patch("/schedules/{schedule_id}", response_model=ReportSchedulePublic)
async def update_schedule(
    schedule_id: UUID,
    payload: ReportScheduleUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportSchedulePublic:
    return await schedules_service.update_schedule(
        session, user=current_user, schedule_id=schedule_id, payload=payload
    )


@router.delete("/schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(
    schedule_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await schedules_service.delete_schedule(
        session, user=current_user, schedule_id=schedule_id
    )


@router.get(
    "/schedules/{schedule_id}/runs",
    response_model=list[ReportScheduleRunPublic],
)
async def list_runs(
    schedule_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReportScheduleRunPublic]:
    return await schedules_service.list_runs(
        session, user=current_user, schedule_id=schedule_id
    )


@router.post(
    "/schedules/{schedule_id}/run-now",
    response_model=ReportScheduleRunPublic,
)
async def run_now(
    schedule_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportScheduleRunPublic:
    schedule = await repo.get_schedule_for_user(
        session, schedule_id=schedule_id, user_id=current_user.id
    )
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    await run_schedule(session, schedule=schedule)
    runs = await repo.list_runs(session, schedule_id=schedule_id, limit=1)
    return ReportScheduleRunPublic.model_validate(runs[0])
