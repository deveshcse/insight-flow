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

from app.agents.frames import resolve_used_documents
from app.agents.graph import stream_csv_qa
from app.agents.nodes import (
    _append_step,
    _follow_up,
    iter_synthesizer_answer,
    resolve_charts,
    sanitize_answer_text,
)
from app.models.user import User
from app.repositories import conversations as conversation_repo
from app.services.analysis_service import _title_from_question
from app.services.conversation_docs import (
    attach_and_set_active,
    docs_to_frame_inputs,
    load_csv_docs_for_user,
)

# Order matches the LangGraph CSV Q&A pipeline. StepStarted is emitted for the
# *upcoming* node so the UI can show which agent is working during LLM calls.
# Synthesizer runs outside the graph so answer tokens can stream live.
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

        raw_ids = props.get("document_ids") or []
        document_ids: list[UUID] = []
        if isinstance(raw_ids, list):
            document_ids = [UUID(str(item)) for item in raw_ids if item]
        if props.get("document_id"):
            primary_id = UUID(str(props["document_id"]))
            if primary_id not in document_ids:
                document_ids.insert(0, primary_id)
        if not document_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="document_ids or document_id is required in forwardedProps",
            )

        # Only an explicit conversation_id means "continue existing".
        # Do not treat a fresh AG-UI thread_id as an existing conversation —
        # that 404s before we can create one.
        conversation_id = None
        if props.get("conversation_id"):
            conversation_id = UUID(str(props["conversation_id"]))

        docs = await load_csv_docs_for_user(
            session, user=user, document_ids=document_ids
        )
        primary = docs[0]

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

        created_new = False
        if conversation is None:
            created_new = True
            new_id = uuid4()
            conversation = await conversation_repo.create_conversation(
                session,
                conversation_id=new_id,
                user_id=user.id,
                document_id=primary.id,
                title=_title_from_question(question),
                thread_id=str(new_id),
            )
            # Conversation must exist in DB before the user message FK insert.
            await session.commit()

        await attach_and_set_active(session, conversation=conversation, docs=docs)
        await session.commit()

        # Persist the question next so its created_at precedes the answer.
        await conversation_repo.add_message(
            session,
            conversation=conversation,
            role="user",
            content=question,
            meta={
                "document_ids": [str(d.id) for d in docs],
                "filenames": [d.filename for d in docs],
            },
        )
        await session.commit()

        asked_questions = await conversation_repo.list_asked_questions(
            session, conversation_id=conversation.id
        )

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
        frame_inputs = docs_to_frame_inputs(docs)

        def _enqueue(item: tuple[str, dict[str, Any]] | None) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, item)

        def _produce() -> None:
            try:
                for item in stream_csv_qa(
                    question=question,
                    frames=frame_inputs,
                    asked_questions=asked_questions,
                    include_synthesizer=False,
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

        # Stream synthesizer prose tokens live; charts stay one-shot after text.
        message_id = str(uuid4())
        yield encode(
            TextMessageStartEvent(message_id=message_id, role="assistant")
        )

        synth_queue: asyncio.Queue[
            tuple[str, Any] | None
        ] = asyncio.Queue()

        def _enqueue_synth(item: tuple[str, Any] | None) -> None:
            loop.call_soon_threadsafe(synth_queue.put_nowait, item)

        def _synthesize() -> None:
            try:
                parts: list[str] = []
                for delta in iter_synthesizer_answer(final_state):
                    parts.append(delta)
                    _enqueue_synth(("token", delta))
                answer_text = (
                    sanitize_answer_text("".join(parts)) or "No answer was produced."
                )
                charts = resolve_charts(final_state)
                next_question = _follow_up(final_state, answer=answer_text)
                detail = (
                    f"Final answer ready · {len(charts)} chart(s)"
                    if charts
                    else "Final answer ready"
                )
                steps = _append_step(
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
                _enqueue_synth(
                    (
                        "done",
                        {
                            "answer": answer_text,
                            "charts": charts,
                            "next_question": next_question,
                            "steps": steps,
                            "used_documents": used_documents,
                        },
                    )
                )
            except Exception as exc:  # noqa: BLE001
                _enqueue_synth(("error", str(exc) or exc.__class__.__name__))
            finally:
                _enqueue_synth(None)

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
                        message_id=message_id,
                        delta=str(payload),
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

        # Charts/suggestions before TextMessageEnd so the client can attach them
        # to the streaming assistant message as it finalizes.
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

        yield encode(TextMessageEndEvent(message_id=message_id))
        yield encode(
            StepFinishedEvent(
                step_name="synthesizer",
                metadata={
                    "detail": (
                        f"Final answer ready · {len(charts)} chart(s)"
                        if charts
                        else "Final answer ready"
                    )
                },
            )
        )

        used_documents = list(final_state.get("used_documents") or [])
        meta = {
            "plan_steps": final_state.get("plan_steps") or [],
            "explorer_code": final_state.get("explorer_code") or None,
            "query_result": final_state.get("query_result") or None,
            "charts": charts,
            "steps": final_state.get("steps") or [],
            "error": final_state.get("error") or None,
            "document_id": str(primary.id),
            "document_ids": [str(d.id) for d in docs],
            "filename": primary.filename,
            "filenames": [d.filename for d in docs],
            "used_documents": used_documents,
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
                    "document_id": str(primary.id),
                    "document_ids": [str(d.id) for d in docs],
                    "created": created_new,
                    "plan_steps": meta["plan_steps"],
                    "explorer_code": meta["explorer_code"],
                    "charts": charts,
                    "steps": meta["steps"],
                    "error": meta["error"],
                    "used_documents": used_documents,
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
