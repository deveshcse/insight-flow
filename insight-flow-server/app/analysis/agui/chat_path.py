"""Lightweight conversational AG-UI path (skips STEP 0 + full graph)."""

from __future__ import annotations

import re
from collections.abc import AsyncIterator
from uuid import UUID, uuid4

from ag_ui.core import (
    RunFinishedEvent,
    RunFinishedSuccessOutcome,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)

from app.analysis import repository as conversation_repo
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.steps import STEP_PROGRESS_DETAIL

_GREETING_RE = re.compile(
    r"^(?:hi+|hii+|hello|hey+|yo|sup|howdy|good\s+(?:morning|afternoon|evening))",
    re.I,
)
_ABUSE_RE = re.compile(r"fuck|stfu|shut\s*up|\bf\s*u+\b", re.I)
_UNSURE_RE = re.compile(
    r"i\s+don'?t\s+know|idk|dunno|whatever|n/?a|hmm+|huh|\?+$",
    re.I,
)


def format_conversational_answer(
    *, question: str, filenames: list[str]
) -> str:
    files = ", ".join(filenames) if filenames else "your files"
    text = (question or "").strip()
    if _GREETING_RE.match(text):
        return (
            f"Hi — I'm InsightFlow. Ask a concrete question about {files}, "
            "or tap a suggested question below."
        )
    if _ABUSE_RE.search(text):
        return (
            "I'm here to analyze your data, not argue. "
            f"Ask something about {files} (totals, trends, breakdowns), "
            "or pick a suggested question."
        )
    if _UNSURE_RE.search(text):
        return (
            "No problem. Try a specific ask — for example totals by category, "
            f"trends over time, or a comparison — using {files}. "
            "You can also tap a suggested question."
        )
    return (
        f"I can analyze {files} when you ask a data question "
        "(totals, averages, trends, comparisons). "
        "Pick a suggested question or type one."
    )


async def stream_conversational_path(ctx: AguiRunContext) -> AsyncIterator[str]:
    """Emit a short reply without prep / planner / explorer."""
    encode = ctx.encode
    tracker = ctx.tracker
    conversation = ctx.conversation

    for chunk in tracker.start(
        "synthesizer",
        detail="Conversational reply · skipped analysis pipeline",
    ):
        yield chunk

    answer = format_conversational_answer(
        question=ctx.question, filenames=ctx.filenames
    )
    message_id = str(uuid4())
    yield encode(TextMessageStartEvent(message_id=message_id, role="assistant"))
    yield encode(TextMessageContentEvent(message_id=message_id, delta=answer))
    yield encode(TextMessageEndEvent(message_id=message_id))

    step_meta = [
        {
            "agent": "synthesizer",
            "status": "completed",
            "detail": "Conversational · no pandas run",
        },
    ]
    for chunk in tracker.finish(
        "synthesizer",
        metadata={"detail": STEP_PROGRESS_DETAIL.get("synthesizer", "Done")},
    ):
        yield chunk

    await conversation_repo.add_message(
        ctx.session,
        conversation=conversation,
        role="assistant",
        content=answer,
        meta={
            "intent": "conversational",
            "lightweight": True,
            "steps": step_meta,
            "document_ids": ctx.document_ids,
            "filenames": ctx.filenames,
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
                "intent": "conversational",
                "steps": step_meta,
            },
            outcome=RunFinishedSuccessOutcome(),
        )
    )
