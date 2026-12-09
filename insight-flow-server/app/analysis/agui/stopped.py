"""User-stop outcome while the LangGraph producer is still running."""

from __future__ import annotations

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


async def emit_stopped(ctx: AguiRunContext) -> AsyncIterator[str]:
    ctx.cancel_event.set()
    encode = ctx.encode
    answer = "Stopped. You can ask again anytime."
    message_id = str(uuid4())
    yield encode(TextMessageStartEvent(message_id=message_id, role="assistant"))
    yield encode(TextMessageContentEvent(message_id=message_id, delta=answer))
    yield encode(TextMessageEndEvent(message_id=message_id))
    await conversation_repo.add_message(
        ctx.session,
        conversation=ctx.conversation,
        role="assistant",
        content=answer,
        meta={
            "cancelled": True,
            "stopped_by_user": True,
            "document_ids": ctx.document_ids,
        },
        message_id=UUID(message_id),
    )
    await ctx.session.commit()
    for chunk in ctx.tracker.close_all(detail="Stopped by user"):
        yield chunk
    yield encode(
        RunFinishedEvent(
            thread_id=ctx.thread_id,
            run_id=ctx.run_id,
            result={
                "conversation_id": str(ctx.conversation.id),
                "thread_id": ctx.thread_id,
                "document_id": str(ctx.primary.id),
                "document_ids": ctx.document_ids,
                "created": ctx.created_new,
                "cancelled": True,
                "stopped_by_user": True,
            },
            outcome=RunFinishedSuccessOutcome(),
        )
    )
    ctx.run_completed = True
