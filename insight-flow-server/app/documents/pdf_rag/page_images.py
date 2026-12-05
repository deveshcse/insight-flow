"""Render PDF pages to PNG bytes with PyMuPDF (already a pdf_rag dependency)."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_ZOOM = 2.0
MAX_SIDE_PX = 1600


def render_pdf_pages_png(
    pdf_bytes: bytes,
    page_numbers: list[int],
    *,
    zoom: float = DEFAULT_ZOOM,
    max_side_px: int = MAX_SIDE_PX,
) -> dict[int, bytes]:
    """Render 1-based page numbers to PNG bytes. Missing pages are omitted."""
    if not pdf_bytes or not page_numbers:
        return {}

    import fitz  # PyMuPDF (via pymupdf4llm)

    wanted = {int(n) for n in page_numbers if int(n) >= 1}
    rendered: dict[int, bytes] = {}
    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf_doc:
        for page_number in sorted(wanted):
            index = page_number - 1
            if index < 0 or index >= pdf_doc.page_count:
                continue
            fitz_page = pdf_doc.load_page(index)
            matrix = _scaled_matrix(fitz_page, zoom=zoom, max_side_px=max_side_px)
            pixmap = fitz_page.get_pixmap(matrix=matrix, alpha=False)
            rendered[page_number] = pixmap.tobytes("png")
    logger.debug(
        "Rendered %s/%s PDF page image(s) for OCR",
        len(rendered),
        len(wanted),
    )
    return rendered


def _scaled_matrix(
    fitz_page: Any, *, zoom: float, max_side_px: int
) -> Any:
    import fitz

    scale = max(zoom, 0.5)
    rect = fitz_page.rect
    width = float(rect.width) * scale
    height = float(rect.height) * scale
    longest = max(width, height)
    if longest > max_side_px > 0:
        scale *= max_side_px / longest
    return fitz.Matrix(scale, scale)
