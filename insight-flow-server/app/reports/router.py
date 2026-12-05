from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.reports import service as report_service
from app.reports.schemas import (
    ReportCreate,
    ReportDetail,
    ReportItemCreate,
    ReportItemPatch,
    ReportItemPublic,
    ReportPublic,
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=list[ReportPublic])
async def list_reports(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReportPublic]:
    return await report_service.list_reports(session, user=current_user)


@router.post("", response_model=ReportPublic, status_code=status.HTTP_201_CREATED)
async def create_report(
    payload: ReportCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportPublic:
    return await report_service.create_report(
        session, user=current_user, payload=payload
    )


@router.get("/{report_id}", response_model=ReportDetail)
async def get_report(
    report_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportDetail:
    return await report_service.get_report(
        session, user=current_user, report_id=report_id
    )


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(
    report_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    await report_service.delete_report(
        session, user=current_user, report_id=report_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{report_id}/items",
    response_model=ReportItemPublic,
    status_code=status.HTTP_201_CREATED,
)
async def add_report_item(
    report_id: UUID,
    payload: ReportItemCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportItemPublic:
    return await report_service.add_item(
        session, user=current_user, report_id=report_id, payload=payload
    )


@router.patch("/{report_id}/items/{item_id}", response_model=ReportItemPublic)
async def patch_report_item(
    report_id: UUID,
    item_id: UUID,
    payload: ReportItemPatch,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportItemPublic:
    return await report_service.patch_item(
        session,
        user=current_user,
        report_id=report_id,
        item_id=item_id,
        payload=payload,
    )


@router.delete(
    "/{report_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_report_item(
    report_id: UUID,
    item_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    await report_service.delete_item(
        session, user=current_user, report_id=report_id, item_id=item_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
