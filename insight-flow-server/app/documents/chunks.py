"""Persistence helpers for PDF RAG document_chunks (pgvector)."""

from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.documents.chunk_models import DocumentChunk


def _vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{float(v):.8f}" for v in values) + "]"


async def delete_for_document(
    session: AsyncSession, *, document_id: UUID
) -> None:
    await session.execute(
        delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )


async def insert_chunks(
    session: AsyncSession,
    *,
    document_id: UUID,
    user_id: UUID,
    rows: list[dict[str, Any]],
) -> int:
    """Insert chunk rows with embeddings."""
    if not rows:
        return 0
    objects = [
        DocumentChunk(
            id=uuid4(),
            document_id=document_id,
            user_id=user_id,
            chunk_index=int(row["chunk_index"]),
            page_number=int(row["page_number"]),
            content=str(row["content"]),
            heading_path=row.get("heading_path"),
            chunk_type=str(row.get("chunk_type") or "text"),
            token_estimate=int(row.get("token_estimate") or 0),
            embedding=list(row["embedding"]),
        )
        for row in rows
    ]
    session.add_all(objects)
    await session.flush()
    return len(objects)


async def similarity_search(
    session: AsyncSession,
    *,
    user_id: UUID,
    document_ids: list[UUID],
    query_embedding: list[float],
    limit: int = 8,
) -> list[dict[str, Any]]:
    if not document_ids or not query_embedding:
        return []
    emb = _vector_literal(query_embedding)
    # Expand ids into bound params — avoids flaky uuid[] binding on asyncpg.
    id_params = {f"d{i}": str(doc_id) for i, doc_id in enumerate(document_ids)}
    in_clause = ", ".join(f"CAST(:{key} AS uuid)" for key in id_params)
    result = await session.execute(
        text(
            f"""
            SELECT
                id::text AS id,
                document_id::text AS document_id,
                page_number,
                content,
                heading_path,
                chunk_type,
                chunk_index,
                1 - (embedding <=> CAST(:emb AS vector)) AS score
            FROM document_chunks
            WHERE user_id = CAST(:user_id AS uuid)
              AND document_id IN ({in_clause})
            ORDER BY embedding <=> CAST(:emb AS vector)
            LIMIT :limit
            """
        ),
        {
            "emb": emb,
            "user_id": str(user_id),
            "limit": limit,
            **id_params,
        },
    )
    return [dict(row) for row in result.mappings().all()]


async def count_for_document(
    session: AsyncSession, *, document_id: UUID
) -> int:
    result = await session.execute(
        select(DocumentChunk.id).where(DocumentChunk.document_id == document_id)
    )
    return len(result.all())


async def load_chunks_with_embeddings(
    session: AsyncSession,
    *,
    user_id: UUID,
    document_ids: list[UUID],
) -> list[dict[str, Any]]:
    """Load all owned chunks (with embeddings) for in-memory PDF tool retrieval."""
    if not document_ids:
        return []
    result = await session.execute(
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            DocumentChunk.page_number,
            DocumentChunk.content,
            DocumentChunk.heading_path,
            DocumentChunk.chunk_type,
            DocumentChunk.chunk_index,
            DocumentChunk.embedding,
        )
        .where(
            DocumentChunk.user_id == user_id,
            DocumentChunk.document_id.in_(document_ids),
        )
        .order_by(DocumentChunk.document_id, DocumentChunk.chunk_index)
    )
    return [
        {
            "id": str(row.id),
            "document_id": str(row.document_id),
            "page_number": int(row.page_number),
            "content": row.content,
            "heading_path": row.heading_path,
            "chunk_type": row.chunk_type,
            "chunk_index": int(row.chunk_index),
            "embedding": list(row.embedding),
        }
        for row in result.all()
    ]
