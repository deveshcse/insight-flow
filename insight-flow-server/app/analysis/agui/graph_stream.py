"""Produce LangGraph updates in a thread and map them to AG-UI SSE chunks."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from ag_ui.core import (
    CustomEvent,
    ToolCallArgsEvent,
    ToolCallEndEvent,
    ToolCallResultEvent,
    ToolCallStartEvent,
)
from fastapi import Request

from app.agents.graph import stream_csv_qa
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.steps import (
    STEP_PROGRESS_DETAIL,
    next_pipeline_step,
    step_after_agent,
)
from app.analysis.agui.stopped import emit_stopped
from app.analysis.agui.worker_scopes import agui_thread_scopes
from app.usage import get_usage_run


async def _client_gone(request: Request | None) -> bool:
    if request is None:
        return False
    try:
        return await request.is_disconnected()
    except Exception:  # noqa: BLE001
        return False


def _tool_call_chunks(encode, node_state: dict[str, Any]) -> list[str]:
    tool_id = str(uuid4())
    code = node_state.get("explorer_code") or ""
    out = [
        encode(
            ToolCallStartEvent(
                tool_call_id=tool_id, tool_call_name="pandas_analyze"
            )
        )
    ]
    if code:
        out.append(encode(ToolCallArgsEvent(tool_call_id=tool_id, delta=code)))
    out.append(encode(ToolCallEndEvent(tool_call_id=tool_id)))
    out.append(
        encode(
            ToolCallResultEvent(
                message_id=str(uuid4()),
                tool_call_id=tool_id,
                content=json.dumps(
                    {
                        "result": node_state.get("query_result") or {},
                        "error": node_state.get("error") or None,
                    },
                    default=str,
                ),
                role="tool",
            )
        )
    )
    return out


def _finish_node_chunks(
    ctx: AguiRunContext, node_name: str, node_state: dict
) -> list[str]:
    node_steps = node_state.get("steps") or []
    meta: dict[str, Any] = {}
    if node_steps:
        latest = node_steps[-1] if isinstance(node_steps[-1], dict) else {}
        if latest.get("detail"):
            meta["detail"] = latest["detail"]
        if latest.get("status"):
            meta["status"] = latest["status"]
    out = ctx.tracker.finish(node_name, metadata=meta or None)
    nxt = next_pipeline_step(node_name, ctx.merged_ui_state)
    if nxt:
        out.extend(
            ctx.tracker.start(
                nxt,
                detail=STEP_PROGRESS_DETAIL.get(nxt, f"Running {nxt}…"),
            )
        )
    return out


async def stream_graph_updates(ctx: AguiRunContext) -> AsyncIterator[str]:
    """Run stream_csv_qa and yield AG-UI events until graph end/interrupt/cancel."""
    encode = ctx.encode
    tracker = ctx.tracker
    queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def _enqueue(item: tuple[str, dict[str, Any]] | None) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, item)

    # Capture before executor — thread pools do not inherit ContextVars.
    usage_buf = get_usage_run()

    def _produce() -> None:
        with agui_thread_scopes(ctx, usage_buf):
            try:
                for item in stream_csv_qa(
                    question=ctx.question or " ",
                    frames=ctx.frame_inputs,
                    asked_questions=ctx.asked_questions,
                    include_synthesizer=False,
                    thread_id=ctx.thread_id,
                    auto_approve_hitl=False,
                    resume=ctx.resume_value,
                    cancel_event=ctx.cancel_event,
                    trace_metadata={
                        "conversation_id": str(ctx.conversation.id),
                        "run_id": ctx.run_id,
                        "document_ids": ctx.document_ids,
                        "path": "agui",
                    },
                ):
                    if ctx.cancel_event.is_set():
                        _enqueue(("__cancelled__", {"detail": "Stopped by user"}))
                        break
                    _enqueue(item)
            except Exception as exc:  # noqa: BLE001
                _enqueue(("__error__", {"error": str(exc)}))
            finally:
                _enqueue(None)

    producer = loop.run_in_executor(None, _produce)

    while True:
        if await _client_gone(ctx.request):
            ctx.cancel_event.set()
        try:
            item = await asyncio.wait_for(queue.get(), timeout=0.4)
        except TimeoutError:
            if ctx.cancel_event.is_set():
                break
            continue
        if item is None:
            break

        node_name, node_state = item
        if node_name == "__error__":
            raise RuntimeError(node_state.get("error") or "Analysis failed")
        if node_name == "__cancelled__":
            async for chunk in emit_stopped(ctx):
                yield chunk
            return
        if node_name == "__interrupt__":
            ctx.interrupt_payload = node_state
            continue
        if node_name == "__end__":
            # Prefer stream merged state, but keep any UI-accumulated fields
            # (explorer result) if the end payload is sparse.
            ctx.final_state = {**ctx.merged_ui_state, **(node_state or {})}
            continue
        if node_name == "__prep__":
            detail = str(node_state.get("detail") or "Preparing data…")
            status_value = str(node_state.get("status") or "running")
            prep_step = "data_prep" if not ctx.is_resume else "approval_gate"
            yield encode(
                CustomEvent(
                    name="step_progress",
                    value={"step": prep_step, "detail": detail},
                )
            )
            if status_value == "completed" and not ctx.is_resume:
                for chunk in tracker.finish(
                    "data_prep", metadata={"detail": detail}
                ):
                    yield chunk
                for chunk in tracker.start(
                    "discovery",
                    detail="Publishing schema from STEP 0 profiles…",
                ):
                    yield chunk
            continue

        # Silent orchestrator — start the chosen tool step only.
        if node_name == "agent":
            ctx.merged_ui_state = {**ctx.merged_ui_state, **node_state}
            nxt = step_after_agent(ctx.merged_ui_state)
            if nxt:
                for chunk in tracker.start(
                    nxt,
                    detail=STEP_PROGRESS_DETAIL.get(nxt, f"Running {nxt}…"),
                ):
                    yield chunk
            continue

        if node_name == "csv_explorer":
            if "csv_explorer" not in tracker.open:
                for chunk in tracker.start(
                    "csv_explorer",
                    detail=STEP_PROGRESS_DETAIL["csv_explorer"],
                ):
                    yield chunk
            for chunk in _tool_call_chunks(encode, node_state):
                yield chunk

        ctx.merged_ui_state = {**ctx.merged_ui_state, **node_state}
        for chunk in _finish_node_chunks(ctx, node_name, node_state):
            yield chunk

    await producer
