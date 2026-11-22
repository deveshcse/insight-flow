"""Load native PDF pages as Markdown via LangChain PyMuPDF4LLMParser."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Pages with fewer than this many non-whitespace chars look like scans / empty.
MIN_PAGE_CHARS = 40


def load_pdf_markdown_pages(pdf_bytes: bytes, *, filename: str) -> list[dict[str, Any]]:
    """Return one dict per page: page_number (1-based), content, char_count, is_thin.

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
        pages.append(
            {
                "page_number": page_number,
                "content": content,
                "char_count": char_count,
                "is_thin": char_count < MIN_PAGE_CHARS,
            }
        )
    logger.info(
        "PDF markdown load filename=%s pages=%s thin=%s",
        filename,
        len(pages),
        sum(1 for p in pages if p["is_thin"]),
    )
    return pages
