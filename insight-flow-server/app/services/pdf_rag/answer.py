"""Synthesize a cited answer from retrieved PDF chunks."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from datetime import datetime
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.llm.provider import get_chat_model

_SYSTEM_BASE = """You answer questions using only the provided PDF excerpts and prior conversation turns.
Rules:
- Base every claim on the excerpts or earlier turns; if evidence is missing, say so briefly.
- Cite sources inline like [p.12] using the page numbers given.
- Prefer concise, direct answers. Use short bullet lists when helpful.
- Do not invent page numbers, quotes, or facts outside the excerpts.
- Treat 'Present', 'Current', 'Ongoing', 'Till date' as today's date.
- When asked about total work experience:
  1. List each role with its dates and computed months.
  2. Count 'Present' / ongoing roles up to today's date.
  3. Give two totals: all roles including internships, and professional roles only (excluding internships), and state clearly which is which. Do not assume which one the user wants.
- When the question is a follow-up that depends on earlier turns, use the conversation history and never reply that the document lacks information if earlier turns answer it.
"""


def current_date_context() -> str:
    now = datetime.now().astimezone()
    tz_label = now.tzname() or now.strftime("%z") or "UTC"
    return f"{now.date().isoformat()} ({tz_label})"


def build_pdf_rag_system_prompt() -> str:
    return f"Current date: {current_date_context()}.\n\n{_SYSTEM_BASE}"


def history_to_messages(
    chat_history: Sequence[dict[str, str]] | None,
) -> list[BaseMessage]:
    messages: list[BaseMessage] = []
    for turn in chat_history or []:
        content = str(turn.get("content") or "").strip()
        if not content:
            continue
        role = str(turn.get("role") or "").strip().lower()
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    return messages


def format_rag_context(
    chunks: list[dict[str, Any]],
    *,
    filename_by_id: dict[str, str],
) -> str:
    if not chunks:
        return "(no excerpts retrieved)"
    blocks: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        doc_id = str(chunk.get("document_id") or "")
        filename = filename_by_id.get(doc_id, "document.pdf")
        page = chunk.get("page_number")
        heading = str(chunk.get("heading_path") or "").strip()
        header = f"[{index}] {filename} · p.{page}"
        if heading:
            header = f"{header} · {heading}"
        body = str(chunk.get("content") or "").strip()
        blocks.append(f"{header}\n{body}")
    return "\n\n---\n\n".join(blocks)


def iter_pdf_rag_answer(
    *,
    question: str,
    chunks: list[dict[str, Any]],
    filename_by_id: dict[str, str],
    chat_history: Sequence[dict[str, str]] | None = None,
) -> Iterator[str]:
    context = format_rag_context(chunks, filename_by_id=filename_by_id)
    human = (
        f"Question:\n{question.strip()}\n\n"
        f"Excerpts:\n{context}\n\n"
        "Write the answer with [p.N] citations."
    )
    messages: list[BaseMessage] = [
        SystemMessage(content=build_pdf_rag_system_prompt()),
        *history_to_messages(chat_history),
        HumanMessage(content=human),
    ]
    llm = get_chat_model(temperature=0.2)
    for chunk in llm.stream(messages):
        text = getattr(chunk, "content", None)
        if isinstance(text, str) and text:
            yield text
        elif isinstance(text, list):
            for part in text:
                if isinstance(part, str) and part:
                    yield part
                elif isinstance(part, dict) and part.get("type") == "text":
                    piece = part.get("text")
                    if isinstance(piece, str) and piece:
                        yield piece


def citations_from_chunks(
    chunks: list[dict[str, Any]],
    *,
    filename_by_id: dict[str, str],
) -> list[dict[str, Any]]:
    cites: list[dict[str, Any]] = []
    for chunk in chunks:
        doc_id = str(chunk.get("document_id") or "")
        snippet = str(chunk.get("content") or "").strip()
        if len(snippet) > 280:
            snippet = snippet[:277] + "…"
        cites.append(
            {
                "document_id": doc_id,
                "filename": filename_by_id.get(doc_id),
                "page": chunk.get("page_number"),
                "heading_path": chunk.get("heading_path"),
                "score": chunk.get("score"),
                "snippet": snippet,
            }
        )
    return cites
