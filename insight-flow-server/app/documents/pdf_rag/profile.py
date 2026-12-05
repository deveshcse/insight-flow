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
    ocr_pages_succeeded: int = 0,
    ocr_pages_failed: int = 0,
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
        "ocr_pages_succeeded": ocr_pages_succeeded,
        "ocr_pages_failed": ocr_pages_failed,
        "rag_status": rag_status,
        "rag_error": rag_error,
        "notes": [],
        "warnings": list(warnings or []),
        "columns": [],
        "sample_rows": [],
    }


def initial_pdf_profile() -> dict[str, Any]:
    return build_pdf_profile(rag_status="indexing")


def page_counts(pages: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "page_count": len(pages),
        "thin_pages": sum(1 for page in pages if page.get("is_thin")),
        "needs_ocr_pages": sum(
            1 for page in pages if page.get("page_status") == "needs_ocr"
        ),
        "empty_pages": sum(
            1 for page in pages if page.get("page_status") == "empty"
        ),
    }


def ocr_warning_messages(
    *,
    ocr_stats: Any,
    remaining_needs_ocr: int,
) -> list[str]:
    warnings: list[str] = []
    if not getattr(ocr_stats, "attempted", False):
        reason = getattr(ocr_stats, "skipped_reason", None)
        pending = int(getattr(ocr_stats, "pages_requested", 0) or 0)
        if reason == "missing_google_api_key" and pending:
            warnings.append(
                f"{pending} scanned page(s) need OCR — set GOOGLE_API_KEY to enable."
            )
        elif reason == "disabled" and pending:
            warnings.append(
                f"{pending} scanned page(s) need OCR — PDF_OCR_ENABLED is false."
            )
        return warnings
    if ocr_stats.pages_succeeded:
        warnings.append(
            f"OCR extracted text from {ocr_stats.pages_succeeded} page(s)."
        )
    if ocr_stats.pages_failed:
        warnings.append(
            f"OCR failed on {ocr_stats.pages_failed} page(s)."
        )
    if ocr_stats.pages_capped:
        warnings.append(
            f"{ocr_stats.pages_capped} scanned page(s) skipped "
            "(PDF_OCR_MAX_PAGES cap)."
        )
    if remaining_needs_ocr:
        warnings.append(
            f"{remaining_needs_ocr} page(s) still lack extractable text after OCR."
        )
    return warnings
