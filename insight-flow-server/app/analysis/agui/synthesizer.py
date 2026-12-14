"""Stream synthesizer tokens as AG-UI text message events."""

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

from app.agents.frames import resolve_used_documents
from app.agents.nodes import (
    _append_step,
    _follow_up,
    iter_synthesizer_answer,
    resolve_charts,
    sanitize_answer_text,
)
from app.analysis.agui.worker_scopes import agui_thread_scopes
from app.usage import get_usage_run
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.persist import persist_assistant_and_finish
from app.analysis.agui.steps import STEP_PROGRESS_DETAIL


async def stream_synthesizer(ctx: AguiRunContext) -> AsyncIterator[str]:
    encode = ctx.encode
    tracker = ctx.tracker
    final_state = ctx.final_state
    loop = asyncio.get_running_loop()

    for chunk in tracker.start(
        "synthesizer", detail=STEP_PROGRESS_DETAIL["synthesizer"]
    ):
        yield chunk

    message_id = str(uuid4())
    yield encode(TextMessageStartEvent(message_id=message_id, role="assistant"))
    answer_prefix = str(ctx.answer_prefix or "")
    if answer_prefix:
        yield encode(
            TextMessageContentEvent(message_id=message_id, delta=answer_prefix)
        )
    synth_queue: asyncio.Queue[tuple[str, Any] | None] = asyncio.Queue()
    # Follow-ups omit the STEP 0 preamble unless status is blocked/partial.
    final_state["include_data_handling"] = bool(ctx.include_data_handling)

    def _enqueue(item: tuple[str, Any] | None) -> None:
        loop.call_soon_threadsafe(synth_queue.put_nowait, item)

    usage_buf = get_usage_run()

    def _synthesize() -> None:
        with agui_thread_scopes(ctx, usage_buf):
            try:
                parts: list[str] = []
                for delta in iter_synthesizer_answer(final_state):
                    parts.append(delta)
                    _enqueue(("token", delta))
                answer_text = (
                    sanitize_answer_text("".join(parts))
                    or "No answer was produced."
                )
                charts = resolve_charts(final_state)
                next_question = _follow_up(final_state, answer=answer_text)
                detail = (
                    f"Final answer ready · {len(charts)} chart(s)"
                    if charts
                    else "Final answer ready"
                )
                step_rows = _append_step(
                    final_state.get("steps"),
                    agent="synthesizer",
                    status="completed",
                    detail=detail,
                )
                used_documents = list(final_state.get("used_documents") or [])
                if not used_documents:
                    used_documents = resolve_used_documents(
                        frames=list(final_state.get("frames") or []),
                        explorer_code=final_state.get("explorer_code"),
                        filters_used=final_state.get("filters_used"),
                    )
                _enqueue(
                    (
                        "done",
                        {
                            "answer": answer_text,
                            "charts": charts,
                            "next_question": next_question,
                            "steps": step_rows,
                            "used_documents": used_documents,
                        },
                    )
                )
            except Exception as exc:  # noqa: BLE001
                _enqueue(("error", str(exc) or exc.__class__.__name__))
            finally:
                _enqueue(None)

    synth_producer = loop.run_in_executor(None, _synthesize)
    answer = "No answer was produced."
    charts: list[Any] = []
    next_question = None
    while True:
        item = await synth_queue.get()
        if item is None:
            break
        kind, payload = item
        if kind == "token":
            yield encode(
                TextMessageContentEvent(
                    message_id=message_id, delta=str(payload)
                )
            )
        elif kind == "done":
            answer = str(payload.get("answer") or answer)
            charts = list(payload.get("charts") or [])
            next_question = payload.get("next_question")
            final_state["answer"] = answer
            final_state["charts"] = charts
            final_state["next_question"] = next_question
            final_state["steps"] = payload.get("steps") or final_state.get(
                "steps"
            )
            final_state["used_documents"] = payload.get(
                "used_documents"
            ) or final_state.get("used_documents")
        elif kind == "error":
            raise RuntimeError(str(payload) or "Synthesizer failed")

    await synth_producer
    if answer_prefix:
        answer = f"{answer_prefix}{answer}"
        final_state["answer"] = answer
    if charts:
        yield encode(CustomEvent(name="charts", value={"charts": charts}))
    if next_question:
        yield encode(
            CustomEvent(
                name="suggestions", value={"suggestions": [next_question]}
            )
        )
    yield encode(TextMessageEndEvent(message_id=message_id))
    detail = (
        f"Final answer ready · {len(charts)} chart(s)"
        if charts
        else "Final answer ready"
    )
    for chunk in tracker.finish("synthesizer", metadata={"detail": detail}):
        yield chunk
    for chunk in tracker.close_all(detail="Run complete"):
        yield chunk
    async for chunk in persist_assistant_and_finish(
        ctx,
        answer=answer,
        charts=charts,
        next_question=next_question,
        message_id=message_id,
    ):
        yield chunk
