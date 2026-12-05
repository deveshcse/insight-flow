from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.documents.models import Document, DocumentColumn


async def create_document(
    session: AsyncSession,
    *,
    document_id: UUID,
    user_id: UUID,
    filename: str,
    storage_bucket: str,
    storage_path: str,
    file_type: str | None,
    size_bytes: int | None,
    profile: dict[str, Any] | None = None,
    profiled_at: datetime | None = None,
) -> Document:
    doc = Document(
        id=document_id,
        user_id=user_id,
        filename=filename,
        storage_bucket=storage_bucket,
        storage_path=storage_path,
        file_type=file_type,
        size_bytes=size_bytes,
        profile=profile,
        profiled_at=profiled_at,
    )
    session.add(doc)
    await session.flush()
    return doc


async def update_profile(
    session: AsyncSession,
    document: Document,
    *,
    profile: dict[str, Any],
    profiled_at: datetime,
) -> Document:
    document.profile = profile
    document.profiled_at = profiled_at
    session.add(document)
    await session.flush()
    return document


async def replace_columns(
    session: AsyncSession,
    document: Document,
    *,
    columns: list[dict[str, Any]],
    profile: dict[str, Any] | None,
    configured_at: datetime,
) -> Document:
    # Clear via the relationship so cascade delete-orphan stays consistent
    # with the identity map (bulk DELETE leaves stale DocumentColumn instances).
    document.columns.clear()
    await session.flush()

    document.columns = [
        DocumentColumn(
            id=uuid4(),
            document_id=document.id,
            position=int(item["position"]),
            original_name=str(item["original_name"]),
            display_name=str(item["display_name"]),
            description=item.get("description"),
            dtype=item.get("dtype"),
            role=item.get("role"),
            null_count=int(item.get("null_count") or 0),
            unique_count=int(item.get("unique_count") or 0),
            sample_values=list(item.get("sample_values") or []),
            is_ignored=bool(item.get("is_ignored")),
            ignore_reason=item.get("ignore_reason"),
            empty_fill_strategy=str(item.get("empty_fill_strategy") or "leave"),
            empty_fill_value=item.get("empty_fill_value"),
        )
        for item in columns
    ]
    if profile is not None:
        document.profile = profile
        document.profiled_at = configured_at
    document.columns_configured_at = configured_at
    await session.flush()
    return document


async def list_for_user(session: AsyncSession, user_id: UUID) -> list[Document]:
    result = await session.execute(
        select(Document)
        .options(selectinload(Document.columns))
        .where(Document.user_id == user_id)
        .order_by(Document.created_at.desc())
    )
    return list(result.scalars().unique().all())


async def get_for_user(
    session: AsyncSession, *, document_id: UUID, user_id: UUID
) -> Document | None:
    result = await session.execute(
        select(Document)
        .options(selectinload(Document.columns))
        .where(
            Document.id == document_id,
            Document.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def delete_document(session: AsyncSession, document: Document) -> None:
    await session.delete(document)
    await session.flush()
