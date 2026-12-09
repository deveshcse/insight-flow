"""Orchestrate an AG-UI SSE analysis run (thin entrypoint)."""

from __future__ import annotations

import threading
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from ag_ui.core import RunErrorEvent
from ag_ui.core.types import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.parse import forwarded_props, resume_command_value
from app.analysis.agui.run_dispatch import dispatch_agui_run
from app.analysis.agui.run_helpers import friendly_run_error
from app.analysis.agui.steps import StepTracker
from app.auth.models import User
from app.llm.runtime import llm_override_scope
from app.llm.user_credentials import resolve_user_llm_credentials
from app.usage import begin_usage_run, reset_usage_run, schedule_usage_flush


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

    usage_token = begin_usage_run(
        run_id=ctx.run_id,
        user_id=user.id,
        primary_provider=llm_provider,
        primary_model=llm_model,
    )
    try:
        with llm_override_scope(
            llm_provider,
            llm_model,
            api_key=llm_api_key,
            extras=llm_extras,
            keys_by_provider=llm_keys_by_provider,
        ):
            try:
                async for chunk in dispatch_agui_run(ctx):
                    yield chunk
            except Exception as exc:  # noqa: BLE001
                from fastapi import HTTPException

                if isinstance(exc, HTTPException):
                    detail = (
                        exc.detail if isinstance(exc.detail, str) else str(exc.detail)
                    )
                    detail = friendly_run_error(detail)
                    for chunk in tracker.close_all(detail=detail):
                        yield chunk
                    yield encode(
                        RunErrorEvent(message=detail, code=str(exc.status_code))
                    )
                else:
                    detail = friendly_run_error(str(exc) or exc.__class__.__name__)
                    for chunk in tracker.close_all(detail=detail):
                        yield chunk
                    yield encode(
                        RunErrorEvent(message=detail, code="analysis_failed")
                    )
    finally:
        schedule_usage_flush()
        reset_usage_run(usage_token)
