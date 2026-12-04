"""Split PDF Markdown pages with LangChain Markdown chunkers."""

from __future__ import annotations

from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import (
    Language,
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

# Tunable chunking defaults (characters).
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200

_HEADING_KEYS = ("h1", "h2", "h3")

# Structure-aware split on Markdown headings (LangChain MarkdownHeaderTextSplitter).
_HEADER_SPLITTER = MarkdownHeaderTextSplitter(
    headers_to_split_on=[
        ("#", "h1"),
        ("##", "h2"),
        ("###", "h3"),
    ],
    strip_headers=False,
)

# Size/overlap split with Markdown-aware separators (LangChain from_language).
_MARKDOWN_SIZE_SPLITTER = RecursiveCharacterTextSplitter.from_language(
    language=Language.MARKDOWN,
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
)


def _heading_path(metadata: dict[str, Any]) -> str | None:
    parts = [
        str(metadata[key]).strip()
        for key in _HEADING_KEYS
        if metadata.get(key)
    ]
    return " > ".join(parts) if parts else None


def _merge_heading_state(
    carried: dict[str, str], doc_meta: dict[str, Any]
) -> dict[str, str]:
    """Carry heading hierarchy across pages; reset lower levels on new headers."""
    present = [key for key in _HEADING_KEYS if doc_meta.get(key)]
    if not present:
        return dict(carried)
    merged = dict(carried)
    highest_idx = _HEADING_KEYS.index(present[0])
    for key in _HEADING_KEYS[highest_idx:]:
        merged.pop(key, None)
    for key in present:
        value = str(doc_meta[key]).strip()
        if value:
            merged[key] = value
    return merged


def _split_page_markdown(text: str) -> list[Document]:
    """LangChain pipeline: headers first, then Markdown recursive size split."""
    try:
        header_docs = _HEADER_SPLITTER.split_text(text)
    except Exception:  # noqa: BLE001
        header_docs = []
    if not header_docs:
        return _MARKDOWN_SIZE_SPLITTER.create_documents([text])
    return _MARKDOWN_SIZE_SPLITTER.split_documents(header_docs)


def chunk_markdown_pages(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build chunk dicts with page_number, content, heading_path (no embeddings yet)."""
    chunks: list[dict[str, Any]] = []
    carried_headings: dict[str, str] = {}
    for page in pages:
        if page.get("is_thin"):
            continue
        text = str(page.get("content") or "").strip()
        if not text:
            continue
        page_number = int(page["page_number"])
        for doc in _split_page_markdown(text):
            content = str(doc.page_content or "").strip()
            if not content:
                continue
            carried_headings = _merge_heading_state(
                carried_headings, dict(doc.metadata or {})
            )
            chunks.append(
                {
                    "page_number": page_number,
                    "content": content,
                    "heading_path": _heading_path(carried_headings),
                    "token_estimate": max(1, len(content) // 4),
                }
            )
    for index, chunk in enumerate(chunks):
        chunk["chunk_index"] = index
    return chunks
