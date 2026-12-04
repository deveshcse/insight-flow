"""Index a native PDF into pgvector (Markdown load → chunk → embed)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_read_cache import invalidate_documents
from app.core.config import get_settings
from app.llm.embeddings import get_embeddings
from app.repositories import document_chunks as chunk_repo
from app.repositories import documents as document_repo
from app.services import storage_service
from app.services.pdf_rag.chunk_markdown import chunk_markdown_pages
from app.services.pdf_rag.load_markdown import load_pdf_markdown_pages
from app.services.pdf_rag.profile import build_pdf_profile

logger = logging.getLogger(__name__)

EMBED_BATCH = 32
INCLUDE_HEADING_IN_EMBEDDING = True


def build_embedding_text(
    chunk: dict[str, Any],
    *,
    include_heading: bool | None = None,
) -> str:
    """Format chunk text for embedding; optionally prepend heading path."""
    use_heading = (
        INCLUDE_HEADING_IN_EMBEDDING
        if include_heading is None
        else include_heading
    )
    content = str(chunk.get("content") or "")
    heading = str(chunk.get("heading_path") or "").strip()
    if use_heading and heading:
        return f"Section: {heading}\n\n{content}"
    return content


async def _set_profile(
    session: AsyncSession,
    *,
    doc: Any,
    profile: dict[str, Any],
) -> None:
    doc.profile = profile
    doc.profiled_at = datetime.now(UTC)
    await session.commit()
    invalidate_documents(doc.user_id, document_id=doc.id)


async def index_owned_pdf(
    session: AsyncSession,
    *,
    document_id: UUID,
    user_id: UUID,
) -> dict[str, Any]:
    """Download, parse, chunk, embed, and store vectors for one owned PDF."""
    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user_id
    )
    if not doc:
        logger.warning("PDF index skipped; document not found id=%s", document_id)
        return {"rag_status": "failed", "rag_error": "Document not found"}
    if (doc.file_type or "").lower() != "pdf":
        return {"rag_status": "failed", "rag_error": "Not a PDF"}

    await _set_profile(
        session,
        doc=doc,
        profile=build_pdf_profile(rag_status="indexing"),
    )

    try:
        pdf_bytes = storage_service.download_bytes(doc.storage_path)
        pages = load_pdf_markdown_pages(pdf_bytes, filename=doc.filename)
        page_count = len(pages)
        thin_pages = sum(1 for p in pages if p["is_thin"])
        needs_ocr_pages = sum(
            1 for p in pages if p.get("page_status") == "needs_ocr"
        )
        empty_pages = sum(1 for p in pages if p.get("page_status") == "empty")
        usable = [p for p in pages if not p["is_thin"]]

        if page_count == 0 or not usable:
            is_scan = needs_ocr_pages > 0
            profile = build_pdf_profile(
                page_count=page_count,
                thin_pages=thin_pages,
                needs_ocr_pages=needs_ocr_pages,
                empty_pages=empty_pages,
                rag_status="needs_ocr" if is_scan else "failed",
                rag_error=None if is_scan else "PDF has no extractable text or visual content",
                warnings=[
                    "No extractable text layer — scanned PDFs need OCR (not yet supported)."
                    if is_scan
                    else "PDF pages appear blank with no extractable text or images."
                ],
            )
            await chunk_repo.delete_for_document(session, document_id=doc.id)
            await session.commit()
            await _set_profile(session, doc=doc, profile=profile)
            return profile

        chunks = chunk_markdown_pages(pages)
        if not chunks:
            profile = build_pdf_profile(
                page_count=page_count,
                thin_pages=thin_pages,
                rag_status="failed",
                rag_error="Markdown produced no chunks",
                warnings=["Could not split PDF text into retrieval chunks."],
            )
            await chunk_repo.delete_for_document(session, document_id=doc.id)
            await session.commit()
            await _set_profile(session, doc=doc, profile=profile)
            return profile

        settings = get_settings()
        embeddings = get_embeddings(settings=settings)
        dim = settings.embedding_dimensions
        vectors: list[list[float]] = []
        texts = [build_embedding_text(c) for c in chunks]
        for start in range(0, len(texts), EMBED_BATCH):
            batch = texts[start : start + EMBED_BATCH]
            vectors.extend(embeddings.embed_documents(batch))

        rows: list[dict[str, Any]] = []
        for chunk, vector in zip(chunks, vectors, strict=True):
            if len(vector) != dim:
                raise ValueError(
                    f"Embedding dim {len(vector)} != configured {dim}"
                )
            rows.append({**chunk, "embedding": vector})

        await chunk_repo.delete_for_document(session, document_id=doc.id)
        await chunk_repo.insert_chunks(
            session,
            document_id=doc.id,
            user_id=user_id,
            rows=rows,
        )
        warnings: list[str] = []
        if needs_ocr_pages:
            warnings.append(
                f"{needs_ocr_pages} page(s) contain images/drawings without text "
                "and need OCR (not enabled yet)."
            )
        if empty_pages:
            warnings.append(f"{empty_pages} blank page(s) skipped.")
        profile = build_pdf_profile(
            page_count=page_count,
            chunk_count=len(rows),
            thin_pages=thin_pages,
            needs_ocr_pages=needs_ocr_pages,
            empty_pages=empty_pages,
            rag_status="ready",
            warnings=warnings,
        )
        await _set_profile(session, doc=doc, profile=profile)
        logger.info(
            "PDF indexed document_id=%s pages=%s chunks=%s",
            doc.id,
            page_count,
            len(rows),
        )
        return profile
    except Exception as exc:  # noqa: BLE001
        logger.exception("PDF index failed document_id=%s: %s", document_id, exc)
        profile = build_pdf_profile(
            rag_status="failed",
            rag_error=str(exc) or exc.__class__.__name__,
            warnings=["PDF indexing failed."],
        )
        try:
            await chunk_repo.delete_for_document(session, document_id=document_id)
            await session.commit()
            doc = await document_repo.get_for_user(
                session, document_id=document_id, user_id=user_id
            )
            if doc:
                await _set_profile(session, doc=doc, profile=profile)
        except Exception:  # noqa: BLE001
            logger.exception("Could not persist failed PDF profile")
        return profile


async def run_index_pdf_task(*, document_id: UUID, user_id: UUID) -> None:
    """Background entry: open a fresh DB session and index."""
    from app.db.session import AsyncSessionLocal

    if AsyncSessionLocal is None:
        logger.error("PDF index task: database not configured")
        return
    async with AsyncSessionLocal() as session:
        await index_owned_pdf(session, document_id=document_id, user_id=user_id)
