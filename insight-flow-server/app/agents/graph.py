"""Compile and run the CSV Q&A LangGraph workflow (tool-loop agent)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from uuid import UUID, uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from langsmith import traceable

from app.agents.agent_decision import (
    agent_node,
    route_after_agent,
    route_after_discovery_to_agent,
)
from app.agents.checkpointer import get_checkpointer
from app.agents.frames import CsvFrameInput, assign_aliases
from app.agents.nodes import (
    approval_gate_node,
    critic_node,
    csv_explorer_node,
    discovery_node,
    planner_node,
    synthesizer_node,
)
from app.agents.state import CsvQAState, FrameMeta
from app.connectors.csv_prep import prepare_csv_bytes
from app.observability.tracing import redact_trace_inputs


def build_csv_qa_graph(dfs: dict[str, Any], *, include_synthesizer: bool = True):
    """discovery → agent ⇄ tools → synthesizer|END (LLM picks tools)."""
    graph = StateGraph(CsvQAState)
    graph.add_node("discovery", discovery_node)
    graph.add_node("agent", agent_node)
    graph.add_node("planner", planner_node)
    graph.add_node("approval_gate", approval_gate_node)
    graph.add_node(
        "csv_explorer",
        lambda state: csv_explorer_node(state, dfs=dfs),
    )
    graph.add_node("critic", critic_node)

    graph.add_edge(START, "discovery")

    finish = "synthesizer" if include_synthesizer else "end"
    if include_synthesizer:
        graph.add_node("synthesizer", synthesizer_node)

    def _after_discovery(state: CsvQAState) -> str:
        decision = route_after_discovery_to_agent(state)
        if decision == "synthesizer":
            return finish
        return "agent"

    graph.add_conditional_edges(
        "discovery",
        _after_discovery,
        {
            "agent": "agent",
            "synthesizer": "synthesizer" if include_synthesizer else END,
            "end": END,
        },
    )

    def _after_agent(state: CsvQAState) -> str:
        decision = route_after_agent(state)
        if decision == "done":
            return finish
        return decision

    graph.add_conditional_edges(
        "agent",
        _after_agent,
        {
            "planner": "planner",
            "approval_gate": "approval_gate",
            "csv_explorer": "csv_explorer",
            "critic": "critic",
            "synthesizer": "synthesizer" if include_synthesizer else END,
            "end": END,
        },
    )

    graph.add_edge("planner", "agent")
    graph.add_edge("approval_gate", "csv_explorer")
    graph.add_edge("csv_explorer", "agent")
    graph.add_edge("critic", "agent")
    if include_synthesizer:
        graph.add_edge("synthesizer", END)

    return graph.compile(checkpointer=get_checkpointer())


def _load_and_prep(
    csv_bytes: bytes,
    *,
    filename: str = "upload.csv",
    column_config: list[dict[str, Any]] | None = None,
    cached_file_profile: dict[str, Any] | None = None,
    user_context: str | None = None,
):
    return prepare_csv_bytes(
        csv_bytes,
        filename=filename,
        column_config=column_config,
        cached_file_profile=cached_file_profile,
        user_context=user_context,
    )


def _cached_verdict_for_frame(frame: CsvFrameInput) -> dict[str, Any] | None:
    from app.connectors.llm_file_profile import cached_file_profile_from_document_profile

    return cached_file_profile_from_document_profile(frame.profile)


def _user_context_for_frame(frame: CsvFrameInput) -> str | None:
    profile = frame.profile if isinstance(frame.profile, dict) else {}
    text = str(profile.get("user_context") or "").strip()
    return text or None


@traceable(
    name="data_prep_load_frames",
    run_type="chain",
    process_inputs=redact_trace_inputs,
)
def _prepare_frames(
    frames: list[CsvFrameInput],
) -> tuple[dict[str, Any], list[FrameMeta]]:
    aliases = assign_aliases([f.filename for f in frames])
    dfs: dict[str, Any] = {}
    meta: list[FrameMeta] = []
    for alias, frame in zip(aliases, frames, strict=True):
        df, prep_profile = _load_and_prep(
            frame.csv_bytes,
            filename=frame.filename,
            column_config=frame.column_config,
            cached_file_profile=_cached_verdict_for_frame(frame),
            user_context=_user_context_for_frame(frame),
        )
        dfs[alias] = df
        meta.append(
            {
                "document_id": str(frame.document_id),
                "filename": frame.filename,
                "alias": alias,
                "profile": frame.profile or prep_profile,
                "prep_profile": prep_profile,
            }
        )
    return dfs, meta


def _initial_state(
    *,
    question: str,
    frame_metas: list[FrameMeta],
    asked_questions: list[str] | None = None,
    auto_approve_hitl: bool = False,
) -> CsvQAState:
    asked = [q.strip() for q in (asked_questions or []) if q and str(q).strip()]
    current = question.strip()
    if current and current not in asked:
        asked = [*asked, current]
    primary = frame_metas[0]
    # Explicit empty analysis channels so a reused checkpointer thread cannot
    # carry stale explorer/critic/synth values into a new ask.
    return {
        "question": current,
        "document_id": str(primary.get("document_id") or ""),
        "filename": str(primary.get("filename") or ""),
        "profile": primary.get("profile") or primary.get("prep_profile") or {},
        "prep_profile": primary.get("prep_profile") or {},
        "frames": frame_metas,
        "asked_questions": asked,
        "auto_approve_hitl": auto_approve_hitl,
        "plan_steps": [],
        "explorer_code": "",
        "filters_used": [],
        "query_result": {},
        "critic_ok": False,
        "critic_issues": [],
        "critic_notes": "",
        "critic_revision_hint": None,
        "critic_pass": 0,
        "hitl_required": False,
        "hitl_approved": None,
        "hitl_request": None,
        "agent_action": "",
        "agent_round": 0,
        "answer": "",
        "charts": [],
        "next_question": None,
        "used_documents": [],
        "error": "",
        "steps": [],
    }


def _normalize_frame_inputs(
    *,
    frames: list[CsvFrameInput] | None,
    question: str,
    document_id: UUID | None,
    filename: str | None,
    profile: dict[str, Any] | None,
    csv_bytes: bytes | None,
    column_config: list[dict[str, Any]] | None,
) -> list[CsvFrameInput]:
    if frames:
        if not frames:
            raise ValueError("At least one CSV frame is required")
        return frames
    if document_id is None or csv_bytes is None or not filename:
        raise ValueError("frames or document_id/csv_bytes/filename required")
    return [
        CsvFrameInput(
            document_id=document_id,
            filename=filename,
            csv_bytes=csv_bytes,
            profile=profile,
            column_config=column_config,
        )
    ]


def _thread_config(
    thread_id: str,
    *,
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    config: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
    if metadata:
        config["metadata"] = metadata
    if tags:
        config["tags"] = tags
    return config


def _interrupt_payload(raw: Any) -> dict[str, Any]:
    """Normalize LangGraph __interrupt__ update into a JSON-friendly dict."""
    interrupts: list[dict[str, Any]] = []
    items = raw
    if not isinstance(items, (list, tuple)):
        items = (items,)
    for item in items:
        value = getattr(item, "value", None)
        interrupt_id = getattr(item, "id", None) or ""
        if value is None and isinstance(item, dict):
            value = item.get("value")
            interrupt_id = str(item.get("id") or interrupt_id)
        if not isinstance(value, dict):
            value = {"raw": value}
        interrupts.append(
            {
                "id": str(interrupt_id),
                "reason": str(value.get("reason") or "approval_required"),
                "message": value.get("message"),
                "metadata": value,
            }
        )
    return {"interrupts": interrupts}


@traceable(
    name="csv_qa_invoke",
    run_type="chain",
    process_inputs=redact_trace_inputs,
)
def run_csv_qa(
    *,
    question: str,
    frames: list[CsvFrameInput] | None = None,
    document_id: UUID | None = None,
    filename: str | None = None,
    profile: dict[str, Any] | None = None,
    csv_bytes: bytes | None = None,
    column_config: list[dict[str, Any]] | None = None,
    asked_questions: list[str] | None = None,
    thread_id: str | None = None,
    trace_metadata: dict[str, Any] | None = None,
) -> CsvQAState:
    """Blocking ask path — auto-approves HITL (no interactive gate)."""
    inputs = _normalize_frame_inputs(
        frames=frames,
        question=question,
        document_id=document_id,
        filename=filename,
        profile=profile,
        csv_bytes=csv_bytes,
        column_config=column_config,
    )
    dfs, frame_metas = _prepare_frames(inputs)
    initial = _initial_state(
        question=question,
        frame_metas=frame_metas,
        asked_questions=asked_questions,
        auto_approve_hitl=True,
    )
    app = build_csv_qa_graph(dfs)
    tid = thread_id or str(uuid4())
    meta = {"thread_id": tid, **(trace_metadata or {})}
    return app.invoke(
        initial,
        config=_thread_config(tid, metadata=meta, tags=["csv_qa", "ask"]),
    )


@traceable(
    name="csv_qa_pipeline",
    run_type="chain",
    process_inputs=redact_trace_inputs,
)
def stream_csv_qa(
    *,
    question: str,
    frames: list[CsvFrameInput] | None = None,
    document_id: UUID | None = None,
    filename: str | None = None,
    profile: dict[str, Any] | None = None,
    csv_bytes: bytes | None = None,
    column_config: list[dict[str, Any]] | None = None,
    asked_questions: list[str] | None = None,
    include_synthesizer: bool = True,
    thread_id: str,
    auto_approve_hitl: bool = False,
    resume: Any | None = None,
    cancel_event: Any | None = None,
    trace_metadata: dict[str, Any] | None = None,
) -> Iterator[tuple[str, CsvQAState]]:
    """Yield (node_name, state_update) pairs, then ('__end__' | '__interrupt__', …).

    Also yields ``("__prep__", {detail, status})`` while STEP 0 runs, so the UI
    can show real progress instead of a stuck Discovery step.
    """
    inputs = _normalize_frame_inputs(
        frames=frames,
        question=question,
        document_id=document_id,
        filename=filename,
        profile=profile,
        csv_bytes=csv_bytes,
        column_config=column_config,
    )
    meta = {
        "thread_id": thread_id,
        "resume": bool(resume is not None),
        **(trace_metadata or {}),
    }
    graph_tags = ["csv_qa", "agui" if not include_synthesizer else "stream"]

    def _cancelled() -> bool:
        return bool(cancel_event is not None and cancel_event.is_set())

    if resume is not None:
        # Re-download/prep so explorer closures match the resumed thread.
        if _cancelled():
            yield "__cancelled__", {"detail": "Stopped by user"}  # type: ignore[misc]
            return
        yield "__prep__", {  # type: ignore[misc]
            "detail": "Reloading CSVs to resume analysis…",
            "status": "running",
        }
        dfs, frame_metas = _prepare_frames(inputs)
        yield "__prep__", {  # type: ignore[misc]
            "detail": f"Ready · {len(frame_metas)} file(s)",
            "status": "completed",
        }
        app = build_csv_qa_graph(dfs, include_synthesizer=include_synthesizer)
        config = _thread_config(thread_id, metadata=meta, tags=graph_tags)
        stream_input: Any = Command(resume=resume)
        merged: CsvQAState = dict(app.get_state(config).values or {})
    else:
        if _cancelled():
            yield "__cancelled__", {"detail": "Stopped by user"}  # type: ignore[misc]
            return
        yield "__prep__", {  # type: ignore[misc]
            "detail": "Loading CSVs · STEP 0 full-file profile…",
            "status": "running",
        }
        dfs, frame_metas = _prepare_frames(inputs)
        if _cancelled():
            yield "__cancelled__", {"detail": "Stopped by user"}  # type: ignore[misc]
            return
        rows = 0
        for meta_row in frame_metas:
            profile = meta_row.get("prep_profile") or {}
            shape = profile.get("shape") or [profile.get("row_count") or 0, 0]
            try:
                rows += int(shape[0] or 0)
            except (TypeError, ValueError):
                pass
        dq_bits = []
        for meta_row in frame_metas:
            dq = (meta_row.get("prep_profile") or {}).get("data_quality_report") or {}
            if dq.get("summary"):
                dq_bits.append(str(dq["summary"])[:80])
        detail = f"Prepared {len(frame_metas)} file(s) · {rows:,} row(s)"
        if dq_bits:
            detail = f"{detail} · {dq_bits[0]}"
        yield "__prep__", {"detail": detail, "status": "completed"}  # type: ignore[misc]

        app = build_csv_qa_graph(dfs, include_synthesizer=include_synthesizer)
        config = _thread_config(thread_id, metadata=meta, tags=graph_tags)
        initial = _initial_state(
            question=question,
            frame_metas=frame_metas,
            asked_questions=asked_questions,
            auto_approve_hitl=auto_approve_hitl,
        )
        stream_input = initial
        merged = dict(initial)

    for update in app.stream(stream_input, config, stream_mode="updates"):
        if _cancelled():
            yield "__cancelled__", {"detail": "Stopped by user"}  # type: ignore[misc]
            return
        if not isinstance(update, dict):
            continue
        if "__interrupt__" in update:
            payload = _interrupt_payload(update["__interrupt__"])
            yield "__interrupt__", payload  # type: ignore[misc]
            return
        for node_name, node_state in update.items():
            if not isinstance(node_state, dict):
                continue
            merged = {**merged, **node_state}
            yield node_name, dict(node_state)
    yield "__end__", merged
