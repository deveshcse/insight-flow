"""Retrieve top-k PDF chunks from pgvector for a question."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.llm.embeddings import get_embeddings
from app.repositories import document_chunks as chunk_repo


async def retrieve_chunks(
    session: AsyncSession,
    *,
    user_id: UUID,
    document_ids: list[UUID],
    question: str,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    text = (question or "").strip()
    if not text or not document_ids:
        return []
    settings = get_settings()
    k = limit if limit is not None else settings.pdf_rag_top_k
    embeddings = get_embeddings(settings=settings)
    query_vec = embeddings.embed_query(text)
    return await chunk_repo.similarity_search(
        session,
        user_id=user_id,
        document_ids=document_ids,
        query_embedding=query_vec,
        limit=k,
    )
