"""HITL interrupt and approval-gate cancel outcomes."""

from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

from ag_ui.core import (
    CustomEvent,
    Interrupt,
    RunFinishedEvent,
    RunFinishedInterruptOutcome,
    RunFinishedSuccessOutcome,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)

from app.agents.nodes import sanitize_answer_text
from app.analysis import repository as conversation_repo
from app.analysis.agui.context import AguiRunContext


async def stream_interrupt(ctx: AguiRunContext) -> AsyncIterator[str]:
    payload = ctx.interrupt_payload or {}
    raw_interrupts = payload.get("interrupts") or []
    ag_interrupts: list[Interrupt] = []
    for item in raw_interrupts:
        meta = item.get("metadata") if isinstance(item, dict) else None
        ag_interrupts.append(
            Interrupt(
                id=str(item.get("id") or uuid4()),
                reason=str(item.get("reason") or "approval_required"),
                message=item.get("message"),
                metadata=meta if isinstance(meta, dict) else item,
            )
        )
    if not ag_interrupts:
        ag_interrupts.append(
            Interrupt(
                id=str(uuid4()),
                reason="approval_required",
                message="Approval required before analysis continues.",
            )
        )

    yield ctx.encode(
        CustomEvent(
            name="hitl_approval",
            value={
                "interrupts": [
                    {
                        "id": i.id,
                        "reason": i.reason,
                        "message": i.message,
                        "metadata": i.metadata,
                    }
                    for i in ag_interrupts
                ],
                "conversation_id": str(ctx.conversation.id),
                "thread_id": ctx.thread_id,
                "document_ids": ctx.document_ids,
            },
        )
    )
    for chunk in ctx.tracker.finish(
        "approval_gate",
        metadata={"detail": "Waiting for approval", "status": "pending"},
    ):
        yield chunk
    for chunk in ctx.tracker.close_all(detail="Paused for approval"):
        yield chunk
    yield ctx.encode(
        RunFinishedEvent(
            thread_id=ctx.thread_id,
            run_id=ctx.run_id,
            result={
                "conversation_id": str(ctx.conversation.id),
                "thread_id": ctx.thread_id,
                "document_id": str(ctx.primary.id),
                "document_ids": ctx.document_ids,
                "created": ctx.created_new,
                "interrupted": True,
            },
            outcome=RunFinishedInterruptOutcome(interrupts=ag_interrupts),
        )
    )


async def stream_gate_cancelled(ctx: AguiRunContext) -> AsyncIterator[str]:
    answer = (
        sanitize_answer_text(str(ctx.final_state.get("error") or ""))
        or "Analysis cancelled before execution."
    )
    message_id = str(uuid4())
    yield ctx.encode(
        TextMessageStartEvent(message_id=message_id, role="assistant")
    )
    yield ctx.encode(
        TextMessageContentEvent(message_id=message_id, delta=answer)
    )
    yield ctx.encode(TextMessageEndEvent(message_id=message_id))
    await conversation_repo.add_message(
        ctx.session,
        conversation=ctx.conversation,
        role="assistant",
        content=answer,
        meta={
            "cancelled": True,
            "steps": ctx.final_state.get("steps") or [],
            "document_ids": ctx.document_ids,
        },
        message_id=UUID(message_id),
    )
    await ctx.session.commit()
    for chunk in ctx.tracker.close_all(detail="Cancelled"):
        yield chunk
    yield ctx.encode(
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
            },
            outcome=RunFinishedSuccessOutcome(),
        )
    )
