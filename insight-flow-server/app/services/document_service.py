from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.document import Document
from app.models.user import User
from app.repositories import documents as document_repo
from app.schemas.documents import DocumentDownloadResponse, DocumentPublic
from app.services import storage_service
from app.services.csv_profiler import profile_csv_bytes

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".pdf"}
CONTENT_TYPES = {
    ".csv": "text/csv",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".pdf": "application/pdf",
}
PROFILEABLE_TYPES = {"csv"}


def _validate_filename(filename: str | None) -> tuple[str, str]:
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Filename is required"
        )
    name = Path(filename).name
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    return name, ext


async def upload_document(
    session: AsyncSession, *, user: User, file: UploadFile
) -> DocumentPublic:
    settings = get_settings()
    filename, ext = _validate_filename(file.filename)
    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file"
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_size_mb} MB limit",
        )

    file_type = ext.lstrip(".")
    profile = None
    profiled_at = None
    if file_type in PROFILEABLE_TYPES:
        profile = profile_csv_bytes(content)
        profiled_at = datetime.now(UTC)

    document_id = uuid4()
    storage_path = storage_service.build_storage_path(user.id, document_id, filename)
    content_type = file.content_type or CONTENT_TYPES[ext]
    bucket = storage_service.upload_bytes(
        storage_path=storage_path,
        content=content,
        content_type=content_type,
    )

    try:
        doc = await document_repo.create_document(
            session,
            document_id=document_id,
            user_id=user.id,
            filename=filename,
            storage_bucket=bucket,
            storage_path=storage_path,
            file_type=file_type,
            size_bytes=len(content),
            profile=profile,
            profiled_at=profiled_at,
        )
        await session.commit()
        await session.refresh(doc)
    except Exception:
        storage_service.delete_object(storage_path)
        raise

    return DocumentPublic.model_validate(doc)


async def list_documents(session: AsyncSession, *, user: User) -> list[DocumentPublic]:
    docs = await document_repo.list_for_user(session, user.id)
    return [DocumentPublic.model_validate(doc) for doc in docs]


async def get_document(
    session: AsyncSession, *, user: User, document_id: UUID
) -> DocumentPublic:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    return DocumentPublic.model_validate(doc)


async def profile_document(
    session: AsyncSession, *, user: User, document_id: UUID
) -> DocumentPublic:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    if (doc.file_type or "").lower() not in PROFILEABLE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profiling is currently only supported for CSV files",
        )

    content = storage_service.download_bytes(doc.storage_path)
    profile = profile_csv_bytes(content)
    doc = await document_repo.update_profile(
        session,
        doc,
        profile=profile,
        profiled_at=datetime.now(UTC),
    )
    await session.commit()
    await session.refresh(doc)
    return DocumentPublic.model_validate(doc)


async def get_download(
    session: AsyncSession, *, user: User, document_id: UUID
) -> DocumentDownloadResponse:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    url = storage_service.create_signed_url(doc.storage_path)
    return DocumentDownloadResponse(
        document_id=doc.id,
        filename=doc.filename,
        download_url=url,
        expires_in_seconds=storage_service.SIGNED_URL_SECONDS,
    )


async def delete_document(
    session: AsyncSession, *, user: User, document_id: UUID
) -> None:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    storage_path = doc.storage_path
    await document_repo.delete_document(session, doc)
    await session.commit()
    storage_service.delete_object(storage_path)


async def _owned_document(
    session: AsyncSession, *, user_id: UUID, document_id: UUID
) -> Document:
    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user_id
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return doc
