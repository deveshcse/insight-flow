from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document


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
) -> Document:
    doc = Document(
        id=document_id,
        user_id=user_id,
        filename=filename,
        storage_bucket=storage_bucket,
        storage_path=storage_path,
        file_type=file_type,
        size_bytes=size_bytes,
    )
    session.add(doc)
    await session.flush()
    return doc


async def list_for_user(session: AsyncSession, user_id: UUID) -> list[Document]:
    result = await session.execute(
        select(Document)
        .where(Document.user_id == user_id)
        .order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())


async def get_for_user(
    session: AsyncSession, *, document_id: UUID, user_id: UUID
) -> Document | None:
    result = await session.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def delete_document(session: AsyncSession, document: Document) -> None:
    await session.delete(document)
    await session.flush()
