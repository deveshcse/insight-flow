"""Orchestrate an AG-UI SSE analysis run (thin entrypoint)."""

from __future__ import annotations

import threading
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

from ag_ui.core import RunErrorEvent, RunStartedEvent
from ag_ui.core.types import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.intent import classify_question_intent
from app.llm.runtime import llm_override_scope
from app.llm.user_credentials import resolve_user_llm_credentials
from app.models.user import User
from app.repositories.conversation_memory import find_reusable_answer
from app.services.agui_service.chat_path import stream_conversational_path
from app.services.agui_service.context import AguiRunContext
from app.services.agui_service.finalize import (
    stream_gate_cancelled,
    stream_interrupt,
)
from app.services.agui_service.graph_stream import stream_graph_updates
from app.services.agui_service.parse import (
    forwarded_props,
    parse_document_ids,
    resume_command_value,
)
from app.services.agui_service.pdf_rag_path import stream_pdf_rag_path
from app.services.agui_service.prepare import prepare_new_ask, prepare_resume
from app.services.agui_service.reuse_path import stream_reuse_path
from app.services.agui_service.run_helpers import (
    emit_run_meta,
    friendly_run_error,
)
from app.services.agui_service.steps import StepTracker
from app.services.agui_service.suggest_path import stream_suggestion_path
from app.services.agui_service.synthesizer import stream_synthesizer
from app.services.conversation_docs import (
    docs_to_frame_inputs,
    load_ask_docs_for_user,
)


async def stream_agui_run(
    session: AsyncSession,
    *,
    user: User,
    input_data: RunAgentInput,
    accept: str | None,
    request: Request | None = None,
) -> AsyncIterator[str]:
    encoder = EventEncoder(accept=accept)

    def encode(event: Any) -> str:
        return encoder.encode(event)

    tracker = StepTracker(encode)
    props = forwarded_props(input_data)
    resume_value = resume_command_value(input_data)
    llm_provider = str(props.get("llm_provider") or "").strip() or None
    llm_model = str(props.get("llm_model") or "").strip() or None
    llm_api_key, llm_extras, llm_keys_by_provider = (
        await resolve_user_llm_credentials(
            session, user_id=user.id, provider=llm_provider
        )
    )
    ctx = AguiRunContext(
        session=session,
        user=user,
        input_data=input_data,
        request=request,
        encode=encode,
        tracker=tracker,
        cancel_event=threading.Event(),
        run_id=input_data.run_id or str(uuid4()),
        thread_id=input_data.thread_id or str(uuid4()),
        resume_value=resume_value,
        is_resume=resume_value is not None,
        llm_provider=llm_provider,
        llm_model=llm_model,
        llm_api_key=llm_api_key,
        llm_extras=llm_extras,
        llm_keys_by_provider=llm_keys_by_provider,
    )

    with llm_override_scope(
        llm_provider,
        llm_model,
        api_key=llm_api_key,
        extras=llm_extras,
        keys_by_provider=llm_keys_by_provider,
    ):
        try:
            document_ids = parse_document_ids(props)
            if not document_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="document_ids or document_id is required in forwardedProps",
                )
            if props.get("conversation_id"):
                ctx.conversation_id = UUID(str(props["conversation_id"]))

            ask_mode, ctx.docs = await load_ask_docs_for_user(
                session, user=user, document_ids=document_ids
            )
            ctx.primary = ctx.docs[0]
            ctx.frame_inputs = (
                docs_to_frame_inputs(ctx.docs) if ask_mode == "csv" else []
            )

            if ctx.is_resume:
                if ask_mode != "csv":
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Resume is only supported for CSV analysis runs",
                    )
                await prepare_resume(ctx)
                yield encode(
                    RunStartedEvent(
                        thread_id=ctx.thread_id,
                        run_id=ctx.run_id,
                        input=input_data,
                    )
                )
                yield encode(emit_run_meta(ctx))
                for chunk in tracker.start(
                    "approval_gate", detail="Resuming after approval…"
                ):
                    yield chunk
            else:
                await prepare_new_ask(ctx)
                yield encode(
                    RunStartedEvent(
                        thread_id=ctx.thread_id,
                        run_id=ctx.run_id,
                        input=input_data,
                    )
                )
                yield encode(emit_run_meta(ctx))
                intent = classify_question_intent(ctx.question)
                if intent == "conversational":
                    async for chunk in stream_conversational_path(ctx):
                        yield chunk
                    return
                if intent == "suggest_questions":
                    async for chunk in stream_suggestion_path(ctx):
                        yield chunk
                    return
                prior = await find_reusable_answer(
                    ctx.session,
                    conversation_id=ctx.conversation.id,
                    question=ctx.question,
                )
                if prior:
                    async for chunk in stream_reuse_path(ctx, prior):
                        yield chunk
                    return
                if ask_mode == "pdf":
                    async for chunk in stream_pdf_rag_path(ctx):
                        yield chunk
                    return
                for chunk in tracker.start(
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
            async for chunk in stream_synthesizer(ctx):
                yield chunk
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
            detail = friendly_run_error(detail)
            for chunk in tracker.close_all(detail=detail):
                yield chunk
            yield encode(RunErrorEvent(message=detail, code=str(exc.status_code)))
        except Exception as exc:  # noqa: BLE001
            detail = friendly_run_error(str(exc) or exc.__class__.__name__)
            for chunk in tracker.close_all(detail=detail):
                yield chunk
            yield encode(RunErrorEvent(message=detail, code="analysis_failed"))
