"""Load native PDF pages as Markdown via LangChain PyMuPDF4LLMLoader."""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Pages with fewer than this many non-whitespace chars look like scans / empty.
MIN_PAGE_CHARS = 40


def load_pdf_markdown_pages(pdf_bytes: bytes, *, filename: str) -> list[dict[str, Any]]:
    """Return one dict per page: page_number (1-based), content, char_count, is_thin."""
    if not pdf_bytes:
        return []

    suffix = Path(filename or "document.pdf").suffix.lower() or ".pdf"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = Path(tmp.name)

        from langchain_pymupdf4llm import PyMuPDF4LLMLoader

        loader = PyMuPDF4LLMLoader(file_path=str(tmp_path), mode="page")
        documents = loader.load()
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)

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
