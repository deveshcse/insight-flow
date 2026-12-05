"""Index a PDF into pgvector (Markdown load → optional OCR → chunk → embed)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_read_cache import invalidate_documents
from app.core.config import get_settings
from app.documents import chunks as chunk_repo
from app.documents import repository as document_repo
from app.documents import storage as storage_service
from app.documents.pdf_rag.chunk_markdown import chunk_markdown_pages
from app.documents.pdf_rag.embedding_text import (  # noqa: F401 (re-export)
    INCLUDE_HEADING_IN_EMBEDDING,
    build_embedding_text,
)
from app.documents.pdf_rag.load_markdown import load_pdf_markdown_pages
from app.documents.pdf_rag.ocr import enrich_pages_with_ocr
from app.documents.pdf_rag.profile import (
    build_pdf_profile,
    ocr_warning_messages,
    page_counts,
)
from app.llm.embeddings import get_embeddings

logger = logging.getLogger(__name__)

EMBED_BATCH = 32


async def _set_profile(
    session: AsyncSession, *, doc: Any, profile: dict[str, Any]
) -> None:
    doc.profile = profile
    doc.profiled_at = datetime.now(UTC)
    await session.commit()
    invalidate_documents(doc.user_id, document_id=doc.id)


async def index_owned_pdf(
    session: AsyncSession, *, document_id: UUID, user_id: UUID
) -> dict[str, Any]:
    """Download, parse, OCR if needed, chunk, embed, and store vectors."""
    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user_id
    )
    if not doc:
        logger.warning("PDF index skipped; document not found id=%s", document_id)
        return {"rag_status": "failed", "rag_error": "Document not found"}
    if (doc.file_type or "").lower() != "pdf":
        return {"rag_status": "failed", "rag_error": "Not a PDF"}

    await _set_profile(
        session, doc=doc, profile=build_pdf_profile(rag_status="indexing")
    )

    try:
        settings = get_settings()
        pdf_bytes = storage_service.download_bytes(doc.storage_path)
        pages = load_pdf_markdown_pages(pdf_bytes, filename=doc.filename)
        ocr_stats = enrich_pages_with_ocr(pdf_bytes, pages, settings=settings)
        counts = page_counts(pages)
        usable = [page for page in pages if not page["is_thin"]]
        ocr_warnings = ocr_warning_messages(
            ocr_stats=ocr_stats,
            remaining_needs_ocr=counts["needs_ocr_pages"],
        )

        if counts["page_count"] == 0 or not usable:
            is_scan = counts["needs_ocr_pages"] > 0
            if is_scan and ocr_stats.skipped_reason == "missing_google_api_key":
                status, error = "needs_ocr", "OCR requires GOOGLE_API_KEY"
            elif is_scan and ocr_stats.attempted:
                status, error = "needs_ocr", "OCR could not extract text from scanned pages"
            elif is_scan:
                status, error = "needs_ocr", None
            else:
                status, error = "failed", "PDF has no extractable text or visual content"
            if not ocr_warnings:
                ocr_warnings = [
                    "PDF pages appear blank with no extractable text or images."
                    if not is_scan
                    else "Scanned pages have no extractable text after OCR."
                ]
            profile = build_pdf_profile(
                **_profile_counts(counts, ocr_stats),
                rag_status=status,
                rag_error=error,
                warnings=ocr_warnings,
            )
            await chunk_repo.delete_for_document(session, document_id=doc.id)
            await session.commit()
            await _set_profile(session, doc=doc, profile=profile)
            return profile

        chunks = chunk_markdown_pages(pages)
        if not chunks:
            profile = build_pdf_profile(
                **_profile_counts(counts, ocr_stats),
                rag_status="failed",
                rag_error="Markdown produced no chunks",
                warnings=["Could not split PDF text into retrieval chunks."],
            )
            await chunk_repo.delete_for_document(session, document_id=doc.id)
            await session.commit()
            await _set_profile(session, doc=doc, profile=profile)
            return profile

        embeddings = get_embeddings(settings=settings)
        dim = settings.embedding_dimensions
        texts = [build_embedding_text(chunk) for chunk in chunks]
        vectors: list[list[float]] = []
        for start in range(0, len(texts), EMBED_BATCH):
            vectors.extend(
                embeddings.embed_documents(texts[start : start + EMBED_BATCH])
            )
        rows: list[dict[str, Any]] = []
        for chunk, vector in zip(chunks, vectors, strict=True):
            if len(vector) != dim:
                raise ValueError(
                    f"Embedding dim {len(vector)} != configured {dim}"
                )
            rows.append({**chunk, "embedding": vector})

        await chunk_repo.delete_for_document(session, document_id=doc.id)
        await chunk_repo.insert_chunks(
            session, document_id=doc.id, user_id=user_id, rows=rows
        )
        warnings = list(ocr_warnings)
        if counts["empty_pages"]:
            warnings.append(f"{counts['empty_pages']} blank page(s) skipped.")
        profile = build_pdf_profile(
            **_profile_counts(counts, ocr_stats),
            chunk_count=len(rows),
            rag_status="ready",
            warnings=warnings,
        )
        await _set_profile(session, doc=doc, profile=profile)
        logger.info(
            "PDF indexed document_id=%s pages=%s chunks=%s ocr_ok=%s",
            doc.id,
            counts["page_count"],
            len(rows),
            ocr_stats.pages_succeeded,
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


def _profile_counts(counts: dict[str, int], ocr_stats: Any) -> dict[str, int]:
    return {
        "page_count": counts["page_count"],
        "thin_pages": counts["thin_pages"],
        "needs_ocr_pages": counts["needs_ocr_pages"],
        "empty_pages": counts["empty_pages"],
        "ocr_pages_succeeded": int(getattr(ocr_stats, "pages_succeeded", 0) or 0),
        "ocr_pages_failed": int(getattr(ocr_stats, "pages_failed", 0) or 0),
    }


async def run_index_pdf_task(*, document_id: UUID, user_id: UUID) -> None:
    """Background entry: open a fresh DB session and index."""
    from app.db.session import AsyncSessionLocal

    if AsyncSessionLocal is None:
        logger.error("PDF index task: database not configured")
        return
    async with AsyncSessionLocal() as session:
        await index_owned_pdf(session, document_id=document_id, user_id=user_id)
