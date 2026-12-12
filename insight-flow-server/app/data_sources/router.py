from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.core.dependencies import get_current_user
from app.data_sources import schema_browse, service, suggest
from app.data_sources.schedules_router import router as schedules_router
from app.data_sources.schemas import (
    DataSourceConnectionProbe,
    DataSourceCreate,
    DataSourcePublic,
    DataSourceSchemaResponse,
    DataSourceTestResult,
    DataSourceUpdate,
    SuggestQuestionsResponse,
)
from app.db.session import get_db

router = APIRouter(prefix="/data-sources", tags=["data-sources"])
router.include_router(schedules_router)


@router.post("", response_model=DataSourcePublic, status_code=status.HTTP_201_CREATED)
async def create_data_source(
    payload: DataSourceCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourcePublic:
    return await service.create_data_source(
        session, user=current_user, payload=payload
    )


@router.get("", response_model=list[DataSourcePublic])
async def list_data_sources(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DataSourcePublic]:
    return await service.list_data_sources(session, user=current_user)


@router.post("/test-connection", response_model=DataSourceTestResult)
async def probe_data_source_connection(
    payload: DataSourceConnectionProbe,
    current_user: User = Depends(get_current_user),
) -> DataSourceTestResult:
    _ = current_user
    return await service.probe_connection(payload)


@router.get("/{data_source_id}", response_model=DataSourcePublic)
async def get_data_source(
    data_source_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourcePublic:
    return await service.get_data_source(
        session, user=current_user, data_source_id=data_source_id
    )


@router.patch("/{data_source_id}", response_model=DataSourcePublic)
async def update_data_source(
    data_source_id: UUID,
    payload: DataSourceUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourcePublic:
    return await service.update_data_source(
        session,
        user=current_user,
        data_source_id=data_source_id,
        payload=payload,
    )


@router.delete("/{data_source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_data_source(
    data_source_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await service.delete_data_source(
        session, user=current_user, data_source_id=data_source_id
    )


@router.post("/{data_source_id}/test", response_model=DataSourceTestResult)
async def test_data_source(
    data_source_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourceTestResult:
    return await service.test_data_source(
        session, user=current_user, data_source_id=data_source_id
    )


@router.get("/{data_source_id}/schema", response_model=DataSourceSchemaResponse)
async def get_schema(
    data_source_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DataSourceSchemaResponse:
    return await schema_browse.get_schema(
        session, user=current_user, data_source_id=data_source_id
    )


@router.post(
    "/{data_source_id}/suggest-questions",
    response_model=SuggestQuestionsResponse,
)
async def suggest_questions(
    data_source_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SuggestQuestionsResponse:
    return await suggest.suggest_questions(
        session, user=current_user, data_source_id=data_source_id
    )
