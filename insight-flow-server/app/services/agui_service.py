"""Stream CSV Q&A as AG-UI SSE events."""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

from ag_ui.core import (
    CustomEvent,
    Interrupt,
    RunErrorEvent,
    RunFinishedEvent,
    RunFinishedInterruptOutcome,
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
from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.frames import resolve_used_documents
from app.agents.graph import stream_csv_qa
from app.agents.intent import classify_question_intent
from app.agents.nodes import (
    _append_step,
    _follow_up,
    iter_synthesizer_answer,
    resolve_charts,
    route_after_critic,
    sanitize_answer_text,
)
from app.agents.suggestions import suggest_starter_questions
from app.models.user import User
from app.repositories import conversations as conversation_repo
from app.services.analysis_service import _title_from_question
from app.services.conversation_docs import (
    attach_and_set_active,
    docs_to_frame_inputs,
    load_csv_docs_for_user,
)
from app.services.document_service import build_analysis_profile

# Order matches the LangGraph CSV Q&A pipeline. StepStarted is emitted for the
# *upcoming* node so the UI can show which agent is working during LLM calls.
# data_prep runs before the graph (STEP 0). Synthesizer streams outside the graph.
PIPELINE_STEPS = (
    "data_prep",
    "discovery",
    "planner",
    "approval_gate",
    "csv_explorer",
    "critic",
    "synthesizer",
)

STEP_PROGRESS_DETAIL = {
    "discovery": "Reading STEP 0 profiles into schema…",
    "planner": "Calling the planner model…",
    "approval_gate": "Estimating scope for approval…",
    "csv_explorer": "Generating and running pandas…",
    "critic": "Verifying result vs question…",
    "synthesizer": "Writing the answer…",
}


class _StepTracker:
    """Keep AG-UI STEP_STARTED / STEP_FINISHED paired for the JS client verifier.

    @ag-ui/client rejects STEP_FINISHED for a step that was never started, and
    rejects a second STEP_STARTED while the same step is still open. Critic
    revisions re-enter csv_explorer, so we must re-open that step explicitly.
    """

    def __init__(self, encode):
        self._encode = encode
        self.open: set[str] = set()

    def start(self, name: str, *, detail: str | None = None) -> list[str]:
        out: list[str] = []
        if name in self.open:
            if detail:
                out.append(
                    self._encode(
                        CustomEvent(
                            name="step_progress",
                            value={"step": name, "detail": detail},
                        )
                    )
                )
            return out
        self.open.add(name)
        out.append(self._encode(StepStartedEvent(step_name=name)))
        if detail:
            out.append(
                self._encode(
                    CustomEvent(
                        name="step_progress",
                        value={"step": name, "detail": detail},
                    )
                )
            )
        return out

    def finish(
        self, name: str, *, metadata: dict[str, Any] | None = None
    ) -> list[str]:
        out: list[str] = []
        if name not in self.open:
            # Defensive: open then close so the client verifier never trips.
            out.extend(self.start(name))
        self.open.discard(name)
        out.append(
            self._encode(
                StepFinishedEvent(step_name=name, metadata=metadata or None)
            )
        )
        return out

    def close_all(self, *, detail: str = "Closed") -> list[str]:
        out: list[str] = []
        for name in list(self.open):
            out.extend(self.finish(name, metadata={"detail": detail}))
        return out


def _next_pipeline_step(node_name: str, node_state: dict[str, Any]) -> str | None:
    """Which STEP_STARTED to emit after a graph node finishes."""
    if node_name == "critic":
        decision = route_after_critic(node_state)  # type: ignore[arg-type]
        if decision == "csv_explorer":
            return "csv_explorer"
        if decision == "end":
            return None
        return "synthesizer"
    try:
        idx = PIPELINE_STEPS.index(node_name)
    except ValueError:
        return None
    if 0 <= idx < len(PIPELINE_STEPS) - 1:
        return PIPELINE_STEPS[idx + 1]
    return None


def _format_suggestions_answer(
    *, filenames: list[str], suggestions: list[dict[str, str]]
) -> str:
    files = ", ".join(filenames) if filenames else "your CSV"
    if not suggestions:
        return (
            f"I looked at {files} but could not propose questions yet. "
            "Try asking a specific analysis question."
        )
    lines = [
        f"Here are useful questions you can ask about {files}:",
        "",
    ]
    for index, item in enumerate(suggestions, start=1):
        q = str(item.get("question") or "").strip()
        if not q:
            continue
        lines.append(f"{index}. {q}")
    lines.append("")
    lines.append(
        "Data notes: skipped the full analysis pipeline for this request "
        "(suggestion-only). Pick one of the questions above to run analysis."
    )
    return "\n".join(lines)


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


def _resume_command_value(input_data: RunAgentInput) -> Any | None:
    """Map AG-UI ResumeEntry list → LangGraph Command(resume=…)."""
    entries = getattr(input_data, "resume", None) or []
    if not entries:
        return None
    if len(entries) == 1:
        entry = entries[0]
        status_value = getattr(entry, "status", None)
        if isinstance(entry, dict):
            status_value = entry.get("status")
            payload = entry.get("payload")
        else:
            payload = getattr(entry, "payload", None)
        if str(status_value).lower() == "cancelled":
            return {"approved": False, "cancelled": True}
        if isinstance(payload, dict):
            return payload
        if payload is None:
            return {"approved": True, "status": "resolved"}
        return payload

    # Multi-interrupt map keyed by interrupt id (LangGraph multi-resume form).
    mapped: dict[str, Any] = {}
    for entry in entries:
        if isinstance(entry, dict):
            interrupt_id = str(entry.get("interruptId") or entry.get("interrupt_id") or "")
            status_value = entry.get("status")
            payload = entry.get("payload")
        else:
            interrupt_id = str(
                getattr(entry, "interrupt_id", None)
                or getattr(entry, "interruptId", None)
                or ""
            )
            status_value = getattr(entry, "status", None)
            payload = getattr(entry, "payload", None)
        if str(status_value).lower() == "cancelled":
            mapped[interrupt_id] = {"approved": False, "cancelled": True}
        elif isinstance(payload, dict):
            mapped[interrupt_id] = payload
        else:
            mapped[interrupt_id] = {"approved": True, "status": "resolved"}
    return mapped


def _parse_document_ids(props: dict[str, Any]) -> list[UUID]:
    raw_ids = props.get("document_ids") or []
    document_ids: list[UUID] = []
    if isinstance(raw_ids, list):
        document_ids = [UUID(str(item)) for item in raw_ids if item]
    if props.get("document_id"):
        primary_id = UUID(str(props["document_id"]))
        if primary_id not in document_ids:
            document_ids.insert(0, primary_id)
    return document_ids


async def stream_agui_run(
    session: AsyncSession,
    *,
    user: User,
    input_data: RunAgentInput,
    accept: str | None,
    request: Request | None = None,
) -> AsyncIterator[str]:
    encoder = EventEncoder(accept=accept)
    props = _forwarded_props(input_data)
    run_id = input_data.run_id or str(uuid4())
    thread_id = input_data.thread_id or str(uuid4())
    resume_value = _resume_command_value(input_data)
    is_resume = resume_value is not None
    cancel_event = threading.Event()

    def encode(event: Any) -> str:
        return encoder.encode(event)

    steps = _StepTracker(encode)

    async def _client_gone() -> bool:
        if request is None:
            return False
        try:
            return await request.is_disconnected()
        except Exception:  # noqa: BLE001
            return False

    try:
        document_ids = _parse_document_ids(props)
        if not document_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="document_ids or document_id is required in forwardedProps",
            )

        conversation_id = None
        if props.get("conversation_id"):
            conversation_id = UUID(str(props["conversation_id"]))

        docs = await load_csv_docs_for_user(
            session, user=user, document_ids=document_ids
        )
        primary = docs[0]
        frame_inputs = docs_to_frame_inputs(docs)

        if is_resume:
            if not conversation_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="conversation_id is required to resume an interrupted run",
                )
            conversation = await conversation_repo.get_for_user(
                session, conversation_id=conversation_id, user_id=user.id
            )
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found",
                )
            thread_id = conversation.thread_id
            question = _latest_user_text(input_data.messages) or ""
            asked_questions = await conversation_repo.list_asked_questions(
                session, conversation_id=conversation.id
            )
            created_new = False
            yield encode(
                RunStartedEvent(
                    thread_id=thread_id,
                    run_id=run_id,
                    input=input_data,
                )
            )
            for chunk in steps.start(
                "approval_gate",
                detail="Resuming after approval…",
            ):
                yield chunk
        else:
            question = _latest_user_text(input_data.messages)
            if not question:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A user message is required",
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
                await session.commit()

            await attach_and_set_active(
                session, conversation=conversation, docs=docs
            )
            await session.commit()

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

            # Suggestion-only asks: skip STEP 0 + planner/explorer/critic.
            if classify_question_intent(question) == "suggest_questions":
                for chunk in steps.start(
                    "discovery",
                    detail=(
                        "Suggestion request detected — using saved "
                        "column profiles (no full prep / pandas run)"
                    ),
                ):
                    yield chunk
                suggestions: list[dict[str, str]] = []
                for doc in docs:
                    try:
                        suggestions.extend(
                            suggest_starter_questions(
                                filename=doc.filename,
                                profile=build_analysis_profile(doc),
                            )
                        )
                    except Exception:  # noqa: BLE001
                        continue
                # De-dupe by question text, keep first 5.
                seen: set[str] = set()
                unique: list[dict[str, str]] = []
                for item in suggestions:
                    q = str(item.get("question") or "").strip()
                    if not q or q.lower() in seen:
                        continue
                    seen.add(q.lower())
                    unique.append(item)
                    if len(unique) >= 5:
                        break
                for chunk in steps.finish(
                    "discovery",
                    metadata={
                        "detail": (
                            f"Profile ready · {len(docs)} file(s) · "
                            "skipped heavy STEP 0"
                        )
                    },
                ):
                    yield chunk
                for chunk in steps.start(
                    "synthesizer",
                    detail=STEP_PROGRESS_DETAIL["synthesizer"],
                ):
                    yield chunk
                answer = _format_suggestions_answer(
                    filenames=[d.filename for d in docs],
                    suggestions=unique,
                )
                message_id = str(uuid4())
                yield encode(
                    TextMessageStartEvent(message_id=message_id, role="assistant")
                )
                yield encode(
                    TextMessageContentEvent(message_id=message_id, delta=answer)
                )
                yield encode(TextMessageEndEvent(message_id=message_id))
                if unique:
                    yield encode(
                        CustomEvent(
                            name="suggestions",
                            value={"suggestions": unique},
                        )
                    )
                step_meta = [
                    {
                        "agent": "discovery",
                        "status": "completed",
                        "detail": "Suggestion-only path · saved profiles",
                    },
                    {
                        "agent": "synthesizer",
                        "status": "completed",
                        "detail": f"{len(unique)} suggestion(s)",
                    },
                ]
                for chunk in steps.finish(
                    "synthesizer",
                    metadata={"detail": f"{len(unique)} suggestion(s)"},
                ):
                    yield chunk
                await conversation_repo.add_message(
                    session,
                    conversation=conversation,
                    role="assistant",
                    content=answer,
                    meta={
                        "intent": "suggest_questions",
                        "suggestions": unique,
                        "steps": step_meta,
                        "document_ids": [str(d.id) for d in docs],
                        "filenames": [d.filename for d in docs],
                        "lightweight": True,
                    },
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
                            "intent": "suggest_questions",
                            "suggestions": unique,
                            "steps": step_meta,
                        },
                        outcome=RunFinishedSuccessOutcome(),
                    )
                )
                return

            for chunk in steps.start(
                "data_prep",
                detail="Loading CSVs · STEP 0 prep + data quality…",
            ):
                yield chunk

        final_state: dict[str, Any] = {}
        merged_ui_state: dict[str, Any] = {}
        interrupt_payload: dict[str, Any] | None = None

        queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def _enqueue(item: tuple[str, dict[str, Any]] | None) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, item)

        def _produce() -> None:
            try:
                for item in stream_csv_qa(
                    question=question or " ",
                    frames=frame_inputs,
                    asked_questions=asked_questions,
                    include_synthesizer=False,
                    thread_id=thread_id,
                    auto_approve_hitl=False,
                    resume=resume_value,
                    cancel_event=cancel_event,
                    trace_metadata={
                        "conversation_id": str(conversation.id),
                        "run_id": run_id,
                        "document_ids": [str(d.id) for d in docs],
                        "path": "agui",
                    },
                ):
                    if cancel_event.is_set():
                        _enqueue(("__cancelled__", {"detail": "Stopped by user"}))
                        break
                    _enqueue(item)
            except Exception as exc:  # noqa: BLE001
                _enqueue(("__error__", {"error": str(exc)}))
            finally:
                _enqueue(None)

        producer = loop.run_in_executor(None, _produce)

        while True:
            if await _client_gone():
                cancel_event.set()
            try:
                item = await asyncio.wait_for(queue.get(), timeout=0.4)
            except TimeoutError:
                if cancel_event.is_set():
                    break
                continue
            if item is None:
                break
            node_name, node_state = item
            if node_name == "__error__":
                raise RuntimeError(node_state.get("error") or "Analysis failed")
            if node_name == "__cancelled__":
                cancel_event.set()
                answer = "Stopped. You can ask again anytime."
                message_id = str(uuid4())
                yield encode(
                    TextMessageStartEvent(message_id=message_id, role="assistant")
                )
                yield encode(
                    TextMessageContentEvent(message_id=message_id, delta=answer)
                )
                yield encode(TextMessageEndEvent(message_id=message_id))
                await conversation_repo.add_message(
                    session,
                    conversation=conversation,
                    role="assistant",
                    content=answer,
                    meta={
                        "cancelled": True,
                        "stopped_by_user": True,
                        "document_ids": [str(d.id) for d in docs],
                    },
                )
                await session.commit()
                for chunk in steps.close_all(detail="Stopped by user"):
                    yield chunk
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
                            "cancelled": True,
                            "stopped_by_user": True,
                        },
                        outcome=RunFinishedSuccessOutcome(),
                    )
                )
                return
            if node_name == "__interrupt__":
                interrupt_payload = node_state
                continue
            if node_name == "__end__":
                final_state = node_state
                continue
            if node_name == "__prep__":
                detail = str(node_state.get("detail") or "Preparing data…")
                status_value = str(node_state.get("status") or "running")
                prep_step = "data_prep" if not is_resume else "approval_gate"
                yield encode(
                    CustomEvent(
                        name="step_progress",
                        value={"step": prep_step, "detail": detail},
                    )
                )
                if status_value == "completed" and not is_resume:
                    for chunk in steps.finish(
                        "data_prep", metadata={"detail": detail}
                    ):
                        yield chunk
                    for chunk in steps.start(
                        "discovery",
                        detail="Publishing schema from STEP 0 profiles…",
                    ):
                        yield chunk
                continue

            if node_name == "csv_explorer":
                # Re-open on critic revision loops (step was finished earlier).
                if "csv_explorer" not in steps.open:
                    for chunk in steps.start(
                        "csv_explorer",
                        detail=STEP_PROGRESS_DETAIL["csv_explorer"],
                    ):
                        yield chunk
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

            merged_ui_state = {**merged_ui_state, **node_state}
            step_detail = None
            step_status = None
            node_steps = node_state.get("steps") or []
            if node_steps:
                latest = node_steps[-1] if isinstance(node_steps[-1], dict) else {}
                step_detail = latest.get("detail")
                step_status = latest.get("status")
            meta: dict[str, Any] = {}
            if step_detail:
                meta["detail"] = step_detail
            if step_status:
                meta["status"] = step_status
            for chunk in steps.finish(node_name, metadata=meta or None):
                yield chunk

            nxt = _next_pipeline_step(node_name, merged_ui_state)
            if nxt:
                for chunk in steps.start(
                    nxt,
                    detail=STEP_PROGRESS_DETAIL.get(nxt, f"Running {nxt}…"),
                ):
                    yield chunk

        await producer

        if interrupt_payload is not None:
            raw_interrupts = interrupt_payload.get("interrupts") or []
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

            # Surface HITL payload as a custom event for non-protocol UIs too.
            yield encode(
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
                        "conversation_id": str(conversation.id),
                        "thread_id": thread_id,
                        "document_ids": [str(d.id) for d in docs],
                    },
                )
            )
            for chunk in steps.finish(
                "approval_gate",
                metadata={
                    "detail": "Waiting for approval",
                    "status": "pending",
                },
            ):
                yield chunk
            for chunk in steps.close_all(detail="Paused for approval"):
                yield chunk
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
                        "interrupted": True,
                    },
                    outcome=RunFinishedInterruptOutcome(interrupts=ag_interrupts),
                )
            )
            return

        # Cancelled at gate — persist a short assistant note and finish.
        if final_state.get("hitl_approved") is False:
            answer = (
                sanitize_answer_text(str(final_state.get("error") or ""))
                or "Analysis cancelled before execution."
            )
            message_id = str(uuid4())
            yield encode(
                TextMessageStartEvent(message_id=message_id, role="assistant")
            )
            yield encode(
                TextMessageContentEvent(message_id=message_id, delta=answer)
            )
            yield encode(TextMessageEndEvent(message_id=message_id))
            await conversation_repo.add_message(
                session,
                conversation=conversation,
                role="assistant",
                content=answer,
                meta={
                    "cancelled": True,
                    "steps": final_state.get("steps") or [],
                    "document_ids": [str(d.id) for d in docs],
                },
            )
            await session.commit()
            for chunk in steps.close_all(detail="Cancelled"):
                yield chunk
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
                        "cancelled": True,
                    },
                    outcome=RunFinishedSuccessOutcome(),
                )
            )
            return

        # Stream synthesizer prose tokens live; charts stay one-shot after text.
        for chunk in steps.start(
            "synthesizer",
            detail=STEP_PROGRESS_DETAIL["synthesizer"],
        ):
            yield chunk
        message_id = str(uuid4())
        yield encode(
            TextMessageStartEvent(message_id=message_id, role="assistant")
        )

        synth_queue: asyncio.Queue[tuple[str, Any] | None] = asyncio.Queue()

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
        for chunk in steps.finish(
            "synthesizer",
            metadata={
                "detail": (
                    f"Final answer ready · {len(charts)} chart(s)"
                    if charts
                    else "Final answer ready"
                )
            },
        ):
            yield chunk
        for chunk in steps.close_all(detail="Run complete"):
            yield chunk

        used_documents = list(final_state.get("used_documents") or [])
        meta = {
            "plan_steps": final_state.get("plan_steps") or [],
            "explorer_code": final_state.get("explorer_code") or None,
            "query_result": final_state.get("query_result") or None,
            "charts": charts,
            "steps": final_state.get("steps") or [],
            "error": final_state.get("error") or None,
            "critic_ok": final_state.get("critic_ok"),
            "critic_issues": final_state.get("critic_issues") or [],
            "critic_notes": final_state.get("critic_notes") or None,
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
                    "critic_ok": meta["critic_ok"],
                    "critic_issues": meta["critic_issues"],
                },
                outcome=RunFinishedSuccessOutcome(),
            )
        )
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
        for chunk in steps.close_all(detail=detail):
            yield chunk
        yield encode(RunErrorEvent(message=detail, code=str(exc.status_code)))
    except Exception as exc:  # noqa: BLE001
        detail = str(exc) or exc.__class__.__name__
        if "NOT_FOUND" in detail or "no longer available" in detail.lower():
            detail = (
                "LLM model unavailable. Set DEFAULT_LLM_MODEL to a current "
                "Gemini model (e.g. gemini-3.1-flash-lite) and restart the API."
            )
        for chunk in steps.close_all(detail=detail):
            yield chunk
        yield encode(RunErrorEvent(message=detail, code="analysis_failed"))
