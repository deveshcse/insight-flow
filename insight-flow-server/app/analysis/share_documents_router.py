"""Public share-token document routes (upload + column review)."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis import share_documents
from app.db.session import get_db
from app.documents.schemas import (
    DocumentPublic,
    PrepareColumnsResponse,
    SaveColumnsRequest,
)

router = APIRouter(tags=["analysis-share"])


@router.get("/share/{token}/documents", response_model=list[DocumentPublic])
async def list_shared_documents(
    token: str,
    session: AsyncSession = Depends(get_db),
) -> list[DocumentPublic]:
    return await share_documents.list_shared_documents(session, raw_token=token)


@router.post(
    "/share/{token}/documents",
    response_model=DocumentPublic,
    status_code=status.HTTP_201_CREATED,
)
async def upload_shared_document(
    token: str,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
) -> DocumentPublic:
    return await share_documents.upload_shared_document(
        session, raw_token=token, file=file
    )


@router.get(
    "/share/{token}/documents/{document_id}",
    response_model=DocumentPublic,
)
async def get_shared_document(
    token: str,
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> DocumentPublic:
    return await share_documents.get_shared_document(
        session, raw_token=token, document_id=document_id
    )


@router.post(
    "/share/{token}/documents/{document_id}/prepare-columns",
    response_model=PrepareColumnsResponse,
)
async def prepare_shared_columns(
    token: str,
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
) -> PrepareColumnsResponse:
    return await share_documents.prepare_shared_columns(
        session, raw_token=token, document_id=document_id
    )


@router.put(
    "/share/{token}/documents/{document_id}/columns",
    response_model=DocumentPublic,
)
async def save_shared_columns(
    token: str,
    document_id: UUID,
    payload: SaveColumnsRequest,
    session: AsyncSession = Depends(get_db),
) -> DocumentPublic:
    return await share_documents.save_shared_columns(
        session,
        raw_token=token,
        document_id=document_id,
        payload=payload,
    )
