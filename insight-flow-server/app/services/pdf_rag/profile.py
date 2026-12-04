"""PDF document.profile JSON helpers."""

from __future__ import annotations

from typing import Any


def build_pdf_profile(
    *,
    page_count: int = 0,
    chunk_count: int = 0,
    thin_pages: int = 0,
    needs_ocr_pages: int = 0,
    empty_pages: int = 0,
    rag_status: str = "indexing",
    rag_error: str | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "format": "pdf",
        "row_count": 0,
        "column_count": 0,
        "page_count": page_count,
        "chunk_count": chunk_count,
        "thin_page_count": thin_pages,
        "needs_ocr_page_count": needs_ocr_pages,
        "empty_page_count": empty_pages,
        "rag_status": rag_status,
        "rag_error": rag_error,
        "notes": [],
        "warnings": list(warnings or []),
        "columns": [],
        "sample_rows": [],
    }


def initial_pdf_profile() -> dict[str, Any]:
    return build_pdf_profile(rag_status="indexing")
