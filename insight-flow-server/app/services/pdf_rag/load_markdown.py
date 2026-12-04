"""Load native PDF pages as Markdown via LangChain PyMuPDF4LLMParser."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Literal

logger = logging.getLogger(__name__)

# Pages with fewer than this many non-whitespace chars look like scans / empty.
MIN_PAGE_CHARS = 40
# Vector drawings covering >= 5% of page area (or >= 20 paths) count as visual content.
MIN_DRAWING_AREA_RATIO = 0.05
MIN_DRAWING_COUNT = 20

PageStatus = Literal["ok", "empty", "needs_ocr"]


def classify_page_status(
    char_count: int, *, has_visual_content: bool
) -> PageStatus:
    """Classify a PDF page as ok, empty (skippable), or needs_ocr."""
    if char_count >= MIN_PAGE_CHARS:
        return "ok"
    return "needs_ocr" if has_visual_content else "empty"


def _page_has_visual_content(fitz_page: Any) -> bool:
    """Return True if a PyMuPDF page has embedded images or large drawings."""
    if fitz_page.get_images(full=False):
        return True
    drawings = fitz_page.get_drawings() or []
    if len(drawings) >= MIN_DRAWING_COUNT:
        return True
    page_area = float(fitz_page.rect.width * fitz_page.rect.height)
    if page_area <= 0:
        return False
    for drawing in drawings:
        rect = drawing.get("rect")
        if rect is None:
            continue
        area = float(rect.width * rect.height)
        if area / page_area >= MIN_DRAWING_AREA_RATIO:
            return True
    return False


def _visual_flags_by_page(pdf_bytes: bytes) -> dict[int, bool]:
    """Inspect each 1-based PDF page with PyMuPDF for images or large drawings."""
    import fitz  # PyMuPDF (already installed with pymupdf4llm)

    flags: dict[int, bool] = {}
    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf_doc:
        for index, fitz_page in enumerate(pdf_doc):
            flags[index + 1] = _page_has_visual_content(fitz_page)
    return flags


def load_pdf_markdown_pages(pdf_bytes: bytes, *, filename: str) -> list[dict[str, Any]]:
    """Return one dict per page: page_number, content, char_count, is_thin, page_status.

    Parses from in-memory bytes (no temp file) so Windows cannot hit WinError 32
    when a PyMuPDF handle still holds a path open during cleanup.
    """
    if not pdf_bytes:
        return []

    from langchain_core.documents.base import Blob
    from langchain_pymupdf4llm.pymupdf4llm_parser import PyMuPDF4LLMParser

    source_name = Path(filename or "document.pdf").name
    blob = Blob.from_data(
        pdf_bytes,
        mime_type="application/pdf",
        path=source_name,
    )
    documents = list(PyMuPDF4LLMParser(mode="page").lazy_parse(blob))
    visual_flags = _visual_flags_by_page(pdf_bytes)

    pages: list[dict[str, Any]] = []
    for index, doc in enumerate(documents):
        meta = dict(doc.metadata or {})
        raw_page = meta.get("page")
        try:
            # PyMuPDF4LLM often uses 0-based page; normalize to 1-based.
            page_number = int(raw_page) + 1 if raw_page is not None else index + 1
        except (TypeError, ValueError):
            page_number = index + 1
        content = str(doc.page_content or "").strip()
        char_count = len(content.replace(" ", "").replace("\n", ""))
        has_visual = bool(visual_flags.get(page_number, False))
        page_status = classify_page_status(
            char_count, has_visual_content=has_visual
        )
        pages.append(
            {
                "page_number": page_number,
                "content": content,
                "char_count": char_count,
                "is_thin": page_status != "ok",
                "page_status": page_status,
            }
        )
    logger.info(
        "PDF markdown load filename=%s pages=%s empty=%s needs_ocr=%s",
        filename,
        len(pages),
        sum(1 for p in pages if p["page_status"] == "empty"),
        sum(1 for p in pages if p["page_status"] == "needs_ocr"),
    )
    return pages
