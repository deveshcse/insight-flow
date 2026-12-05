"""Bounded LLM tool loop for PDF answers (tools decide when extra lookups are needed)."""

from __future__ import annotations

import logging
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool

from app.llm.provider import get_chat_model
from app.documents.pdf_rag.answer import (
    current_date_context,
    format_rag_context,
    history_to_messages,
    iter_pdf_rag_answer,
)
from app.documents.pdf_rag.corpus import PdfCorpus

logger = logging.getLogger(__name__)

PDF_TOOL_SYSTEM = """You answer questions about attached PDF documents. You have tools.
- Start from the initial excerpts and prior conversation turns. If they are not enough, call tools.
- Find evidence with search_document_chunks; read context with get_page_text or get_section_text; use list_table_chunks and read_table for tables.
- When the answer needs arithmetic, comparison, filtering, ranking, or any reasoning over table numbers, call compute_over_tables instead of calculating in your head.
- Treat 'Present', 'Current', 'Ongoing', 'Till date' as today's date.
- When the answer involves date durations, timelines, tenure, or overlapping periods, ALWAYS call calculate_date_ranges instead of doing date math in your head.
- When totals can be grouped by category (e.g., internships vs professional roles on a resume), list each item with its dates and computed duration, count 'Present' up to today's date, and report both the overall total and relevant category/filtered totals clearly without assuming which one the user wants.
- When the question is a follow-up that depends on earlier turns, use the conversation history and never reply that the document lacks information if earlier turns answer it.
- The question may need conclusions the document never states outright. Derive them from the evidence, say what you derived, and cite the pages used.
- If the documents and prior turns do not contain enough information, say so plainly. Never invent figures.
- Cite sources inline like [p.12]. Be concise."""


def build_pdf_tool_system_prompt() -> str:
    return f"Current date: {current_date_context()}.\n\n{PDF_TOOL_SYSTEM}"


@dataclass(frozen=True)
class PdfAnswerEvent:
    """kind='token' carries answer text; kind='tool' carries the tool name being run."""

    kind: Literal["token", "tool"]
    value: str


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                parts.append(str(part.get("text") or ""))
        return "".join(parts)
    return ""


def _run_tool(tools_by_name: dict[str, BaseTool], call: dict[str, Any]) -> str:
    """Execute one tool call; errors go back to the model as text so it can recover."""
    tool_obj = tools_by_name.get(str(call.get("name")))
    if tool_obj is None:
        return f"Unknown tool '{call.get('name')}'."
    try:
        return str(tool_obj.invoke(call.get("args") or {}))
    except Exception as exc:  # noqa: BLE001
        return f"Tool error: {exc}"


def _initial_messages(
    question: str,
    hits: list[dict[str, Any]],
    filename_by_id: dict[str, str],
    chat_history: Sequence[dict[str, str]] | None = None,
) -> list[BaseMessage]:
    context = format_rag_context(hits, filename_by_id=filename_by_id)
    human = (
        f"Question:\n{question.strip()}\n\n"
        f"Initial excerpts:\n{context}\n\n"
        "Answer with [p.N] citations. Use tools if the excerpts are insufficient."
    )
    return [
        SystemMessage(content=build_pdf_tool_system_prompt()),
        *history_to_messages(chat_history),
        HumanMessage(content=human),
    ]


def iter_pdf_tool_answer(
    *,
    question: str,
    hits: list[dict[str, Any]],
    corpus: PdfCorpus,
    tools: list[BaseTool],
    max_rounds: int,
    chat_history: Sequence[dict[str, str]] | None = None,
) -> Iterator[PdfAnswerEvent]:
    """Stream answer tokens; run tool calls up to max_rounds, then force a final answer."""
    llm = get_chat_model(temperature=0.2)
    tools_by_name = {t.name: t for t in tools}
    bound_llm = llm.bind_tools(tools)
    filename_by_id = corpus.filename_by_id
    messages = _initial_messages(
        question, hits, filename_by_id, chat_history=chat_history
    )

    for round_index in range(max_rounds + 1):
        is_final_round = round_index >= max_rounds
        model = llm if is_final_round else bound_llm
        accumulated: AIMessage | None = None
        for chunk in model.stream(messages):
            accumulated = chunk if accumulated is None else accumulated + chunk
            text = _text_of(getattr(chunk, "content", None))
            if text:
                yield PdfAnswerEvent("token", text)
        tool_calls = list(getattr(accumulated, "tool_calls", None) or [])
        if accumulated is None or not tool_calls:
            return
        messages.append(accumulated)
        for call in tool_calls:
            yield PdfAnswerEvent("tool", str(call.get("name")))
            messages.append(
                ToolMessage(
                    content=_run_tool(tools_by_name, call),
                    tool_call_id=str(call.get("id") or call.get("name")),
                )
            )


def iter_pdf_answer_events(
    *,
    question: str,
    hits: list[dict[str, Any]],
    corpus: PdfCorpus,
    tools: list[BaseTool],
    max_rounds: int,
    chat_history: Sequence[dict[str, str]] | None = None,
) -> Iterator[PdfAnswerEvent]:
    """Tool loop with fallback to the single-shot answer if tools fail before any text."""
    emitted_text = False
    try:
        for event in iter_pdf_tool_answer(
            question=question,
            hits=hits,
            corpus=corpus,
            tools=tools,
            max_rounds=max_rounds,
            chat_history=chat_history,
        ):
            if event.kind == "token":
                emitted_text = True
            yield event
        return
    except Exception as exc:  # noqa: BLE001
        if emitted_text:
            raise
        logger.warning("PDF tool loop failed, using single-shot answer: %s", exc)

    for delta in iter_pdf_rag_answer(
        question=question,
        chunks=hits,
        filename_by_id=corpus.filename_by_id,
        chat_history=chat_history,
    ):
        yield PdfAnswerEvent("token", delta)
