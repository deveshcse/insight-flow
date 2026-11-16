"""Stream CSV Q&A as AG-UI SSE events."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

from ag_ui.core import (
    CustomEvent,
    RunErrorEvent,
    RunFinishedEvent,
    RunFinishedSuccessOutcome,
    RunStartedEvent,
    StepFinishedEvent,
    StepStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
    ToolCallArgsEvent,
    ToolCallEndEvent,
    ToolCallResultEvent,
    ToolCallStartEvent,
)
from ag_ui.core.types import RunAgentInput
from ag_ui.encoder import EventEncoder
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import stream_csv_qa
from app.models.user import User
from app.repositories import conversations as conversation_repo
from app.repositories import documents as document_repo
from app.services import storage_service
from app.services.analysis_service import _title_from_question

# Order matches the LangGraph CSV Q&A pipeline. StepStarted is emitted for the
# *upcoming* node so the UI can show which agent is working during LLM calls.
PIPELINE_STEPS = ("discovery", "planner", "csv_explorer", "synthesizer")


def _latest_user_text(messages: list[Any]) -> str:
    for message in reversed(messages or []):
        role = getattr(message, "role", None)
        if role != "user":
            continue
        content = getattr(message, "content", "")
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            parts: list[str] = []
            for part in content:
                text = getattr(part, "text", None)
                if text:
                    parts.append(str(text))
                elif isinstance(part, dict) and part.get("text"):
                    parts.append(str(part["text"]))
            joined = " ".join(parts).strip()
            if joined:
                return joined
    return ""


def _forwarded_props(input_data: RunAgentInput) -> dict[str, Any]:
    props = input_data.forwarded_props or {}
    if isinstance(props, dict):
        return props
    if hasattr(props, "model_dump"):
        return props.model_dump()
    return {}


def _chunk_text(text: str, size: int = 48) -> list[str]:
    if not text:
        return []
    return [text[i : i + size] for i in range(0, len(text), size)]


async def stream_agui_run(
    session: AsyncSession,
    *,
    user: User,
    input_data: RunAgentInput,
    accept: str | None,
) -> AsyncIterator[str]:
    encoder = EventEncoder(accept=accept)
    props = _forwarded_props(input_data)
    question = _latest_user_text(input_data.messages)
    run_id = input_data.run_id or str(uuid4())
    thread_id = input_data.thread_id or str(uuid4())

    def encode(event: Any) -> str:
        return encoder.encode(event)

    try:
        if not question:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user message is required",
            )

        document_raw = props.get("document_id")
        if not document_raw:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="document_id is required in forwardedProps",
            )
        document_id = UUID(str(document_raw))

        # Only an explicit conversation_id means "continue existing".
        # Do not treat a fresh AG-UI thread_id as an existing conversation —
        # that 404s before we can create one.
        conversation_id = None
        if props.get("conversation_id"):
            conversation_id = UUID(str(props["conversation_id"]))

        doc = await document_repo.get_for_user(
            session, document_id=document_id, user_id=user.id
        )
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        if (doc.file_type or "").lower() != "csv":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV Q&A currently supports CSV documents only",
            )

        conversation = None
        if conversation_id:
            conversation = await conversation_repo.get_for_user(
                session, conversation_id=conversation_id, user_id=user.id
            )
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found",
                )
            if (
                conversation.document_id
                and conversation.document_id != document_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Conversation is bound to a different document",
                )

        created_new = False
        if conversation is None:
            created_new = True
            new_id = uuid4()
            conversation = await conversation_repo.create_conversation(
                session,
                conversation_id=new_id,
                user_id=user.id,
                document_id=doc.id,
                title=_title_from_question(question),
                thread_id=str(new_id),
            )
            # Conversation must exist in DB before the user message FK insert.
            await session.commit()

        # Persist the question next so its created_at precedes the answer.
        await conversation_repo.add_message(
            session,
            conversation=conversation,
            role="user",
            content=question,
        )
        await session.commit()

        thread_id = conversation.thread_id
        yield encode(
            RunStartedEvent(
                thread_id=thread_id,
                run_id=run_id,
                input=input_data,
            )
        )
        # Announce the first agent before download/prep/LLM work so the UI is
        # not stuck on "Connecting to agents" during long node execution.
        yield encode(StepStartedEvent(step_name=PIPELINE_STEPS[0]))

        final_state: dict[str, Any] = {}

        # Run blocking download + LangGraph stream off the event loop.
        queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def _enqueue(item: tuple[str, dict[str, Any]] | None) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, item)

        def _produce() -> None:
            try:
                csv_bytes = storage_service.download_bytes(doc.storage_path)
                for item in stream_csv_qa(
                    question=question,
                    document_id=doc.id,
                    filename=doc.filename,
                    profile=doc.profile,
                    csv_bytes=csv_bytes,
                ):
                    _enqueue(item)
            except Exception as exc:  # noqa: BLE001
                _enqueue(("__error__", {"error": str(exc)}))
            finally:
                _enqueue(None)

        producer = loop.run_in_executor(None, _produce)

        while True:
            item = await queue.get()
            if item is None:
                break
            node_name, node_state = item
            if node_name == "__error__":
                raise RuntimeError(node_state.get("error") or "Analysis failed")
            if node_name == "__end__":
                final_state = node_state
                continue

            # Node updates arrive only after the agent finishes. Finish the
            # current step, then start the next so the client shows live work.
            if node_name == "csv_explorer":
                tool_id = str(uuid4())
                code = node_state.get("explorer_code") or ""
                yield encode(
                    ToolCallStartEvent(
                        tool_call_id=tool_id,
                        tool_call_name="pandas_analyze",
                    )
                )
                if code:
                    yield encode(
                        ToolCallArgsEvent(tool_call_id=tool_id, delta=code)
                    )
                yield encode(ToolCallEndEvent(tool_call_id=tool_id))
                yield encode(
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

            step_detail = None
            step_status = None
            steps = node_state.get("steps") or []
            if steps:
                latest = steps[-1] if isinstance(steps[-1], dict) else {}
                step_detail = latest.get("detail")
                step_status = latest.get("status")
            meta: dict[str, Any] = {}
            if step_detail:
                meta["detail"] = step_detail
            if step_status:
                meta["status"] = step_status
            yield encode(
                StepFinishedEvent(
                    step_name=node_name,
                    metadata=meta or None,
                )
            )

            try:
                idx = PIPELINE_STEPS.index(node_name)
            except ValueError:
                idx = -1
            if 0 <= idx < len(PIPELINE_STEPS) - 1:
                yield encode(StepStartedEvent(step_name=PIPELINE_STEPS[idx + 1]))

        await producer

        answer = (final_state.get("answer") or "").strip() or "No answer was produced."
        charts = final_state.get("charts") or []
        next_question = final_state.get("next_question")
        message_id = str(uuid4())

        if charts:
            yield encode(
                CustomEvent(name="charts", value={"charts": charts})
            )
        if next_question:
            yield encode(
                CustomEvent(
                    name="suggestions",
                    value={"suggestions": [next_question]},
                )
            )

        yield encode(
            TextMessageStartEvent(message_id=message_id, role="assistant")
        )
        for chunk in _chunk_text(answer):
            yield encode(
                TextMessageContentEvent(message_id=message_id, delta=chunk)
            )
            await asyncio.sleep(0)
        yield encode(TextMessageEndEvent(message_id=message_id))

        meta = {
            "plan_steps": final_state.get("plan_steps") or [],
            "explorer_code": final_state.get("explorer_code") or None,
            "query_result": final_state.get("query_result") or None,
            "charts": charts,
            "steps": final_state.get("steps") or [],
            "error": final_state.get("error") or None,
            "document_id": str(doc.id),
            "filename": doc.filename,
            "next_question": next_question,
        }
        await conversation_repo.add_message(
            session,
            conversation=conversation,
            role="assistant",
            content=answer,
            meta=meta,
        )
        await session.commit()

        yield encode(
            RunFinishedEvent(
                thread_id=thread_id,
                run_id=run_id,
                result={
                    "conversation_id": str(conversation.id),
                    "thread_id": thread_id,
                    "document_id": str(doc.id),
                    "created": created_new,
                    "plan_steps": meta["plan_steps"],
                    "explorer_code": meta["explorer_code"],
                    "charts": charts,
                    "steps": meta["steps"],
                    "error": meta["error"],
                    "next_question": next_question,
                },
                outcome=RunFinishedSuccessOutcome(),
            )
        )
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
        yield encode(RunErrorEvent(message=detail, code=str(exc.status_code)))
    except Exception as exc:  # noqa: BLE001
        detail = str(exc) or exc.__class__.__name__
        if "NOT_FOUND" in detail or "no longer available" in detail.lower():
            detail = (
                "LLM model unavailable. Set DEFAULT_LLM_MODEL to a current "
                "Gemini model (e.g. gemini-3.1-flash-lite) and restart the API."
            )
        yield encode(RunErrorEvent(message=detail, code="analysis_failed"))
