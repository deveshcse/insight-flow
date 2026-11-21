"""Split PDF Markdown pages with LangChain Markdown chunkers."""

from __future__ import annotations

from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import (
    Language,
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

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
    chunk_size=1200,
    chunk_overlap=200,
)


def _heading_path(metadata: dict[str, Any]) -> str | None:
    parts = [
        str(metadata[key]).strip()
        for key in ("h1", "h2", "h3")
        if metadata.get(key)
    ]
    return " > ".join(parts) if parts else None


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
            chunks.append(
                {
                    "page_number": page_number,
                    "content": content,
                    "heading_path": _heading_path(dict(doc.metadata or {})),
                    "token_estimate": max(1, len(content) // 4),
                }
            )
    for index, chunk in enumerate(chunks):
        chunk["chunk_index"] = index
    return chunks
