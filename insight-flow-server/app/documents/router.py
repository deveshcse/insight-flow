from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.auth.models import User
from app.documents.schemas import (
    DocumentColumnPublic,
    DocumentDownloadResponse,
    DocumentPublic,
    PrepareColumnsResponse,
    SaveColumnsRequest,
)
from app.documents import service as document_service

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentPublic, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentPublic:
    return await document_service.upload_document(
        session, user=current_user, file=file
    )


@router.get("", response_model=list[DocumentPublic])
async def list_documents(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DocumentPublic]:
    return await document_service.list_documents(session, user=current_user)


@router.get("/{document_id}", response_model=DocumentPublic)
async def get_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentPublic:
    return await document_service.get_document(
        session, user=current_user, document_id=document_id
    )


@router.get("/{document_id}/download", response_model=DocumentDownloadResponse)
async def download_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentDownloadResponse:
    return await document_service.get_download(
        session, user=current_user, document_id=document_id
    )


@router.post(
    "/{document_id}/prepare-columns", response_model=PrepareColumnsResponse
)
async def prepare_columns(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PrepareColumnsResponse:
    return await document_service.prepare_columns(
        session, user=current_user, document_id=document_id
    )


@router.put("/{document_id}/columns", response_model=DocumentPublic)
async def save_columns(
    document_id: UUID,
    payload: SaveColumnsRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentPublic:
    return await document_service.save_columns(
        session, user=current_user, document_id=document_id, payload=payload
    )


@router.get(
    "/{document_id}/columns", response_model=list[DocumentColumnPublic]
)
async def list_columns(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DocumentColumnPublic]:
    return await document_service.list_columns(
        session, user=current_user, document_id=document_id
    )


@router.post("/{document_id}/reindex", response_model=DocumentPublic)
async def reindex_pdf(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentPublic:
    return await document_service.reindex_pdf(
        session, user=current_user, document_id=document_id
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await document_service.delete_document(
        session, user=current_user, document_id=document_id
    )
