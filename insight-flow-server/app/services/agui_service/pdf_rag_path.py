"""AG-UI path: retrieve PDF chunks from pgvector and stream a cited answer."""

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

from app.llm.runtime import llm_override_scope
from app.services.agui_service.context import AguiRunContext
from app.services.agui_service.persist import persist_assistant_and_finish
from app.services.agui_service.steps import STEP_PROGRESS_DETAIL
from app.services.pdf_rag.answer import citations_from_chunks, iter_pdf_rag_answer
from app.services.pdf_rag.retrieve import retrieve_chunks


async def stream_pdf_rag_path(ctx: AguiRunContext) -> AsyncIterator[str]:
    encode = ctx.encode
    tracker = ctx.tracker
    loop = asyncio.get_running_loop()
    document_ids = [doc.id for doc in ctx.docs]
    filename_by_id = {str(doc.id): doc.filename for doc in ctx.docs}

    for chunk in tracker.start(
        "data_prep", detail="Retrieving PDF excerpts from pgvector…"
    ):
        yield chunk

    hits = await retrieve_chunks(
        ctx.session,
        user_id=ctx.user.id,
        document_ids=document_ids,
        question=ctx.question,
    )
    citations = citations_from_chunks(hits, filename_by_id=filename_by_id)
    used_documents = [
        {
            "document_id": c["document_id"],
            "filename": c.get("filename"),
            "page": c.get("page"),
            "heading_path": c.get("heading_path"),
        }
        for c in citations
    ]

    for chunk in tracker.finish(
        "data_prep",
        metadata={
            "detail": f"Retrieved {len(hits)} excerpt(s)",
        },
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
                    text = (
                        "I could not find relevant passages in the attached PDF(s). "
                        "Try rephrasing, or confirm the document has a text layer."
                    )
                    parts.append(text)
                    _enqueue(("token", text))
                else:
                    for delta in iter_pdf_rag_answer(
                        question=ctx.question,
                        chunks=hits,
                        filename_by_id=filename_by_id,
                    ):
                        parts.append(delta)
                        _enqueue(("token", delta))
                _enqueue(("done", {"answer": "".join(parts).strip()}))
            except Exception as exc:  # noqa: BLE001
                _enqueue(("error", str(exc) or exc.__class__.__name__))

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
        elif kind == "error":
            raise RuntimeError(str(payload))
        elif kind == "done":
            answer_text = str(payload.get("answer") or "").strip() or (
                "No answer was produced."
            )
            break

    yield encode(TextMessageEndEvent(message_id=message_id))
    yield encode(
        CustomEvent(
            name="pdf_citations",
            value={"citations": citations},
        )
    )

    for chunk in tracker.finish(
        "synthesizer",
        metadata={"detail": f"Answer ready · {len(citations)} citation(s)"},
    ):
        yield chunk

    ctx.final_state = {
        "steps": [
            {
                "agent": "data_prep",
                "status": "completed",
                "detail": f"Retrieved {len(hits)} excerpt(s)",
            },
            {
                "agent": "synthesizer",
                "status": "completed",
                "detail": f"PDF RAG · {len(citations)} citation(s)",
            },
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
    ):
        yield chunk
    ctx.run_completed = True
