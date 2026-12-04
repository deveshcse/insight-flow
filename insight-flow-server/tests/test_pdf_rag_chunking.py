"""Unit tests for PDF Markdown chunking (fixture strings only)."""

from __future__ import annotations

from app.services.pdf_rag.chunk_markdown import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    chunk_markdown_pages,
)


def test_chunk_constants_preserved() -> None:
    assert CHUNK_SIZE == 1200
    assert CHUNK_OVERLAP == 200


def test_heading_continuity_carries_across_pages_and_keeps_page_numbers() -> None:
    pages = [
        {
            "page_number": 1,
            "content": "# Financials\n\n## Revenue\n\nQ1 revenue grew 12%.",
            "is_thin": False,
        },
        {
            "page_number": 2,
            "content": "Q2 revenue continued the upward trend across regions.",
            "is_thin": False,
        },
        {
            "page_number": 3,
            "content": "## Expenses\n\nOperating costs remained flat.",
            "is_thin": False,
        },
        {
            "page_number": 4,
            "content": "# Outlook\n\nGuidance for next year.",
            "is_thin": False,
        },
    ]

    chunks = chunk_markdown_pages(pages)

    assert len(chunks) == 4
    assert chunks[0]["page_number"] == 1
    assert chunks[0]["heading_path"] == "Financials > Revenue"

    # Page 2 has no header -> inherits Page 1's last-seen heading path.
    assert chunks[1]["page_number"] == 2
    assert chunks[1]["heading_path"] == "Financials > Revenue"

    # Page 3 starts with H2 -> inherits H1, replaces H2.
    assert chunks[2]["page_number"] == 3
    assert chunks[2]["heading_path"] == "Financials > Expenses"

    # Page 4 starts with H1 -> resets lower headings.
    assert chunks[3]["page_number"] == 4
    assert chunks[3]["heading_path"] == "Outlook"


def test_heading_continuity_resets_per_document() -> None:
    doc1 = [
        {"page_number": 1, "content": "# Doc One\n\nBody one.", "is_thin": False}
    ]
    doc2 = [
        {"page_number": 1, "content": "Plain page with no header.", "is_thin": False}
    ]

    chunks1 = chunk_markdown_pages(doc1)
    chunks2 = chunk_markdown_pages(doc2)

    assert chunks1[0]["heading_path"] == "Doc One"
    assert chunks2[0]["heading_path"] is None
