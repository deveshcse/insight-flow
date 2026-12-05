"""Unit tests for smarter thin-page detection in PDF Markdown loading."""

from __future__ import annotations

import fitz

from app.documents.pdf_rag.load_markdown import (
    MIN_PAGE_CHARS,
    classify_page_status,
    load_pdf_markdown_pages,
)


def test_classify_page_status_distinguishes_empty_from_needs_ocr() -> None:
    assert classify_page_status(MIN_PAGE_CHARS, has_visual_content=False) == "ok"
    assert classify_page_status(MIN_PAGE_CHARS + 10, has_visual_content=True) == "ok"
    assert classify_page_status(0, has_visual_content=False) == "empty"
    assert classify_page_status(15, has_visual_content=False) == "empty"
    assert classify_page_status(0, has_visual_content=True) == "needs_ocr"
    assert classify_page_status(15, has_visual_content=True) == "needs_ocr"


def test_load_pdf_markdown_pages_detects_text_empty_and_large_drawing() -> None:
    pdf = fitz.open()
    # Page 1: normal text (> 40 non-whitespace chars)
    p1 = pdf.new_page(width=400, height=400)
    p1.insert_text(
        (40, 60),
        "Quarterly revenue analysis shows steady growth across all regions.",
    )
    # Page 2: genuinely blank page
    pdf.new_page(width=400, height=400)
    # Page 3: no text, but a large vector drawing (> 5% of page area)
    p3 = pdf.new_page(width=400, height=400)
    shape = p3.new_shape()
    shape.draw_rect(fitz.Rect(50, 50, 250, 250))
    shape.finish(color=(0, 0, 0), fill=(0.8, 0.8, 0.8))
    shape.commit()

    pdf_bytes = pdf.tobytes()
    pdf.close()

    pages = load_pdf_markdown_pages(pdf_bytes, filename="sample.pdf")

    assert len(pages) == 3
    assert pages[0]["page_status"] == "ok"
    assert pages[0]["is_thin"] is False

    assert pages[1]["page_status"] == "empty"
    assert pages[1]["is_thin"] is True

    assert pages[2]["page_status"] == "needs_ocr"
    assert pages[2]["is_thin"] is True
