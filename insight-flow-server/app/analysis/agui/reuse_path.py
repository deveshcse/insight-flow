"""Replay a prior analysis answer when the user repeats a question."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

from ag_ui.core import (
    CustomEvent,
    RunFinishedEvent,
    RunFinishedSuccessOutcome,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)

from app.agents.chart_rules import stamp_chart_ids
from app.analysis import repository as conversation_repo
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.steps import STEP_PROGRESS_DETAIL


def _reuse_preamble(matched_question: str) -> str:
    short = matched_question.strip()
    if len(short) > 72:
        short = f"{short[:69]}..."
    return (
        f"Reused the earlier answer for “{short}” "
        "(skipped re-running prep and analysis).\n\n"
    )


async def stream_reuse_path(
    ctx: AguiRunContext, prior: dict[str, Any]
) -> AsyncIterator[str]:
    """Stream a stored assistant answer instead of running LangGraph."""
    encode = ctx.encode
    tracker = ctx.tracker
    conversation = ctx.conversation
    meta = dict(prior.get("meta") or {})
    matched = str(prior.get("matched_question") or ctx.question)
    body = str(prior.get("content") or "").strip() or "No prior answer found."
    answer = _reuse_preamble(matched) + body
    raw_charts = meta.get("charts") if isinstance(meta.get("charts"), list) else []
    charts = stamp_chart_ids(
        [chart for chart in raw_charts if isinstance(chart, dict)]
    )
    next_question = meta.get("next_question")

    for chunk in tracker.start(
        "discovery",
        detail="Repeated question · reusing prior analysis result",
    ):
        yield chunk
    for chunk in tracker.finish(
        "discovery",
        metadata={"detail": "Prior answer found · skipped STEP 0 / explorer"},
    ):
        yield chunk

    for chunk in tracker.start(
        "synthesizer", detail=STEP_PROGRESS_DETAIL["synthesizer"]
    ):
        yield chunk

    message_id = str(uuid4())
    yield encode(TextMessageStartEvent(message_id=message_id, role="assistant"))
    yield encode(TextMessageContentEvent(message_id=message_id, delta=answer))
    yield encode(TextMessageEndEvent(message_id=message_id))
    if charts:
        yield encode(CustomEvent(name="charts", value={"charts": charts}))
    if isinstance(next_question, dict) and next_question.get("question"):
        yield encode(
            CustomEvent(
                name="suggestions",
                value={"suggestions": [next_question], "next_question": next_question},
            )
        )

    step_meta = [
        {
            "agent": "discovery",
            "status": "completed",
            "detail": "Reused prior answer",
        },
        {
            "agent": "synthesizer",
            "status": "completed",
            "detail": "Replayed stored answer · no pandas run",
        },
    ]
    for chunk in tracker.finish(
        "synthesizer",
        metadata={"detail": "Reused prior answer"},
    ):
        yield chunk

    await conversation_repo.add_message(
        ctx.session,
        conversation=conversation,
        role="assistant",
        content=answer,
        meta={
            "intent": "reuse",
            "lightweight": True,
            "reused": True,
            "matched_question": matched,
            "charts": charts,
            "next_question": next_question,
            "steps": step_meta,
            "document_ids": ctx.document_ids,
            "filenames": ctx.filenames,
            "used_documents": meta.get("used_documents") or [],
            "query_result": meta.get("query_result"),
            "plan_steps": meta.get("plan_steps") or [],
            "explorer_code": meta.get("explorer_code"),
        },
        message_id=UUID(message_id),
    )
    await ctx.session.commit()
    yield encode(
        RunFinishedEvent(
            thread_id=ctx.thread_id,
            run_id=ctx.run_id,
            result={
                "conversation_id": str(conversation.id),
                "thread_id": ctx.thread_id,
                "document_id": str(ctx.primary.id),
                "document_ids": ctx.document_ids,
                "created": ctx.created_new,
                "intent": "reuse",
                "charts": charts,
                "next_question": next_question,
                "steps": step_meta,
            },
            outcome=RunFinishedSuccessOutcome(),
        )
    )
