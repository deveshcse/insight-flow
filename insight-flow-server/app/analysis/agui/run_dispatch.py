"""AG-UI path dispatch after context is prepared (keeps run.py thin)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

from ag_ui.core import RunStartedEvent
from fastapi import HTTPException, status

from app.agents.intent import classify_question_intent
from app.analysis.agui.chat_path import stream_conversational_path
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.finalize import stream_gate_cancelled, stream_interrupt
from app.analysis.agui.graph_stream import stream_graph_updates
from app.analysis.agui.parse import forwarded_props, parse_document_ids
from app.analysis.agui.pdf_rag_path import stream_pdf_rag_path
from app.analysis.agui.prepare import prepare_new_ask, prepare_resume
from app.analysis.agui.reuse_path import stream_reuse_path
from app.analysis.agui.run_helpers import emit_run_meta
from app.analysis.agui.suggest_path import stream_suggestion_path
from app.analysis.agui.synthesizer import stream_synthesizer
from app.analysis.conversation_docs import (
    docs_to_frame_inputs,
    load_ask_docs_for_user,
)
from app.analysis.memory import find_reusable_answer
from app.usage import note_usage_conversation, set_usage_ask_path


async def dispatch_agui_run(ctx: AguiRunContext) -> AsyncIterator[str]:
    props = forwarded_props(ctx.input_data)
    document_ids = parse_document_ids(props)
    if not document_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="document_ids or document_id is required in forwardedProps",
        )
    if props.get("conversation_id"):
        ctx.conversation_id = UUID(str(props["conversation_id"]))

    ask_mode, ctx.docs = await load_ask_docs_for_user(
        ctx.session, user=ctx.user, document_ids=document_ids
    )
    ctx.primary = ctx.docs[0]
    ctx.frame_inputs = docs_to_frame_inputs(ctx.docs) if ask_mode == "csv" else []

    if ctx.is_resume:
        if ask_mode != "csv":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resume is only supported for CSV analysis runs",
            )
        set_usage_ask_path("csv")
        await prepare_resume(ctx)
        if ctx.conversation is not None:
            note_usage_conversation(ctx.conversation.id)
        yield ctx.encode(
            RunStartedEvent(
                thread_id=ctx.thread_id,
                run_id=ctx.run_id,
                input=ctx.input_data,
            )
        )
        yield ctx.encode(emit_run_meta(ctx))
        for chunk in ctx.tracker.start(
            "approval_gate", detail="Resuming after approval…"
        ):
            yield chunk
    else:
        await prepare_new_ask(ctx)
        if ctx.conversation is not None:
            note_usage_conversation(ctx.conversation.id)
        yield ctx.encode(
            RunStartedEvent(
                thread_id=ctx.thread_id,
                run_id=ctx.run_id,
                input=ctx.input_data,
            )
        )
        yield ctx.encode(emit_run_meta(ctx))
        intent = classify_question_intent(ctx.question)
        if intent == "conversational":
            set_usage_ask_path("chat")
            async for chunk in stream_conversational_path(ctx):
                yield chunk
            return
        if intent == "suggest_questions":
            set_usage_ask_path("suggest")
            async for chunk in stream_suggestion_path(ctx):
                yield chunk
            return
        prior = await find_reusable_answer(
            ctx.session,
            conversation_id=ctx.conversation.id,
            question=ctx.question,
        )
        if prior:
            set_usage_ask_path("reuse")
            async for chunk in stream_reuse_path(ctx, prior):
                yield chunk
            if ctx.reuse_completed:
                return
            # Critic asked for redo or seed invalid — full CSV recalculation.
            set_usage_ask_path("csv")
            ctx.final_state = {}
            ctx.merged_ui_state = {}
            ctx.answer_prefix = ""
        if ask_mode == "pdf":
            set_usage_ask_path("pdf")
            async for chunk in stream_pdf_rag_path(ctx):
                yield chunk
            return
        set_usage_ask_path("csv")
        for chunk in ctx.tracker.start(
            "data_prep",
            detail="Loading CSVs · applying cached STEP 0 profile…",
        ):
            yield chunk

    async for chunk in stream_graph_updates(ctx):
        yield chunk
    if ctx.run_completed:
        return
    if ctx.interrupt_payload is not None:
        async for chunk in stream_interrupt(ctx):
            yield chunk
        return
    if ctx.final_state.get("hitl_approved") is False:
        async for chunk in stream_gate_cancelled(ctx):
            yield chunk
        return
    # Ensure synthesizer sees explorer output even if __end__ was sparse.
    if ctx.merged_ui_state:
        ctx.final_state = {**ctx.merged_ui_state, **ctx.final_state}
    async for chunk in stream_synthesizer(ctx):
        yield chunk
