"""AG-UI path: PDF tool-assisted answer over an in-memory chunk corpus."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from ag_ui.core import (
    CustomEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)

from app.core.config import get_settings
from app.llm.embeddings import get_embeddings
from app.llm.runtime import llm_override_scope
from app.documents import chunks as chunk_repo
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.persist import persist_assistant_and_finish
from app.analysis.agui.steps import STEP_PROGRESS_DETAIL
from app.documents.pdf_rag.answer import citations_from_chunks
from app.documents.pdf_rag.corpus import PdfCorpus, build_pdf_corpus
from app.documents.pdf_rag.query_rewrite import (
    load_recent_chat_history,
    rewrite_followup_query,
)
from app.documents.pdf_rag.tool_loop import iter_pdf_answer_events
from app.documents.pdf_rag.tools import build_pdf_tools

NO_EXCERPTS_MESSAGE = (
    "I could not find relevant passages in the attached PDF(s). "
    "Try rephrasing, or confirm the document has a text layer."
)


def _build_corpus(
    chunks: list[dict[str, Any]], filename_by_id: dict[str, str]
) -> PdfCorpus:
    embeddings = get_embeddings(settings=get_settings())
    return build_pdf_corpus(
        chunks,
        filename_by_id=filename_by_id,
        embed_query=embeddings.embed_query,
    )


async def stream_pdf_rag_path(ctx: AguiRunContext) -> AsyncIterator[str]:
    encode = ctx.encode
    tracker = ctx.tracker
    loop = asyncio.get_running_loop()
    document_ids = [doc.id for doc in ctx.docs]
    filename_by_id = {str(doc.id): doc.filename for doc in ctx.docs}

    for chunk in tracker.start(
        "data_prep", detail="Loading PDF excerpts…"
    ):
        yield chunk

    chat_history = await load_recent_chat_history(
        ctx.session,
        conversation_id=ctx.conversation_id,
        exclude_latest_user_text=ctx.question,
    )

    def _rewrite() -> str:
        with llm_override_scope(ctx.llm_provider, ctx.llm_model, api_key=ctx.llm_api_key, extras=ctx.llm_extras, keys_by_provider=ctx.llm_keys_by_provider):
            return rewrite_followup_query(ctx.question, chat_history)

    retrieval_query = await loop.run_in_executor(None, _rewrite)
    chunks = await chunk_repo.load_chunks_with_embeddings(
        ctx.session, user_id=ctx.user.id, document_ids=document_ids
    )
    corpus = await loop.run_in_executor(None, lambda: _build_corpus(chunks, filename_by_id))
    top_k = get_settings().pdf_rag_top_k
    hits = await loop.run_in_executor(
        None, lambda: corpus.search(retrieval_query, top_k=top_k)
    )

    for chunk in tracker.finish(
        "data_prep",
        metadata={"detail": f"Retrieved {len(hits)} excerpt(s)"},
    ):
        yield chunk

    for chunk in tracker.start(
        "synthesizer",
        detail=STEP_PROGRESS_DETAIL.get("synthesizer", "Writing answer…"),
    ):
        yield chunk

    message_id = str(uuid4())
    yield encode(TextMessageStartEvent(message_id=message_id, role="assistant"))

    queue: asyncio.Queue[tuple[str, Any] | None] = asyncio.Queue()

    def _enqueue(item: tuple[str, Any] | None) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, item)

    def _synthesize() -> None:
        with llm_override_scope(
            ctx.llm_provider,
            ctx.llm_model,
            api_key=ctx.llm_api_key,
            extras=ctx.llm_extras,
            keys_by_provider=ctx.llm_keys_by_provider,
        ):
            try:
                parts: list[str] = []
                if not hits:
                    parts.append(NO_EXCERPTS_MESSAGE)
                    _enqueue(("token", NO_EXCERPTS_MESSAGE))
                else:
                    events = iter_pdf_answer_events(
                        question=ctx.question,
                        hits=hits,
                        corpus=corpus,
                        tools=build_pdf_tools(corpus),
                        max_rounds=get_settings().pdf_rag_max_tool_rounds,
                        chat_history=chat_history,
                    )
                    for event in events:
                        if event.kind == "token":
                            parts.append(event.value)
                            _enqueue(("token", event.value))
                        else:
                            _enqueue(("tool", event.value))
                _enqueue(("done", {"answer": "".join(parts).strip()}))
            except Exception as exc:  # noqa: BLE001
                _enqueue(("error", str(exc) or exc.__class__.__name__))
            finally:
                _enqueue(None)

    loop.run_in_executor(None, _synthesize)

    answer_text = ""
    while True:
        item = await queue.get()
        if item is None:
            break
        kind, payload = item
        if kind == "token":
            yield encode(
                TextMessageContentEvent(message_id=message_id, delta=str(payload))
            )
        elif kind == "tool":
            for chunk in tracker.start(
                "synthesizer", detail=f"Using tool · {payload}"
            ):
                yield chunk
        elif kind == "error":
            raise RuntimeError(str(payload))
        elif kind == "done":
            answer_text = str(payload.get("answer") or "").strip() or (
                "No answer was produced."
            )
            break

    citations = citations_from_chunks(
        corpus.touched_chunks(), filename_by_id=filename_by_id
    )
    used_documents = [
        {
            "document_id": c["document_id"],
            "filename": c.get("filename"),
            "page": c.get("page"),
            "heading_path": c.get("heading_path"),
        }
        for c in citations
    ]

    yield encode(TextMessageEndEvent(message_id=message_id))
    yield encode(CustomEvent(name="pdf_citations", value={"citations": citations}))

    for chunk in tracker.finish(
        "synthesizer",
        metadata={"detail": f"Answer ready · {len(citations)} citation(s)"},
    ):
        yield chunk

    ctx.final_state = {
        "steps": [
            {"agent": "data_prep", "status": "completed", "detail": f"Retrieved {len(hits)} excerpt(s)"},
            {"agent": "synthesizer", "status": "completed", "detail": f"PDF tools · {len(citations)} citation(s)"},
        ],
        "used_documents": used_documents,
        "pdf_citations": citations,
        "plan_steps": [],
        "explorer_code": None,
        "query_result": None,
        "charts": [],
        "error": None,
        "critic_ok": True,
        "critic_issues": [],
        "critic_notes": "pdf_rag",
    }
    async for chunk in persist_assistant_and_finish(
        ctx,
        answer=answer_text,
        charts=[],
        next_question=None,
        message_id=message_id,
    ):
        yield chunk
    ctx.run_completed = True
