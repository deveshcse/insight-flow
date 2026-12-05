"""Unit tests for PDF RAG ingestion helpers."""

from __future__ import annotations

from app.documents.pdf_rag import ingest


def test_build_embedding_text_prepends_heading_when_enabled() -> None:
    chunk = {
        "content": "Q2 revenue rose 15% year over year.",
        "heading_path": "Financials > Revenue",
    }

    embedded = ingest.build_embedding_text(chunk)

    assert embedded == "Section: Financials > Revenue\n\nQ2 revenue rose 15% year over year."
    # Stored chunk content remains clean and unmodified.
    assert chunk["content"] == "Q2 revenue rose 15% year over year."
    assert chunk["heading_path"] == "Financials > Revenue"


def test_build_embedding_text_skips_prefix_when_disabled_or_missing() -> None:
    with_heading = {
        "content": "Body text.",
        "heading_path": "Intro",
    }
    without_heading = {
        "content": "Body text.",
        "heading_path": None,
    }

    assert ingest.build_embedding_text(with_heading, include_heading=False) == "Body text."
    assert ingest.build_embedding_text(without_heading, include_heading=True) == "Body text."
