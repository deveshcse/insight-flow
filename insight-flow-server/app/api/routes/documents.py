from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.documents import DocumentDownloadResponse, DocumentPublic
from app.services import document_service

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


@router.post("/{document_id}/profile", response_model=DocumentPublic)
async def profile_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentPublic:
    return await document_service.profile_document(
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
