"""Compile and run the CSV Q&A LangGraph workflow."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.agents.frames import CsvFrameInput, assign_aliases
from app.agents.nodes import (
    csv_explorer_node,
    discovery_node,
    planner_node,
    synthesizer_node,
)
from app.agents.state import CsvQAState, FrameMeta
from app.connectors.csv_prep import prepare_dataframe
from app.connectors.pandas_explorer import load_dataframe


def build_csv_qa_graph(dfs: dict[str, Any], *, include_synthesizer: bool = True):
    graph = StateGraph(CsvQAState)
    graph.add_node("discovery", discovery_node)
    graph.add_node("planner", planner_node)
    graph.add_node(
        "csv_explorer",
        lambda state: csv_explorer_node(state, dfs=dfs),
    )

    graph.add_edge(START, "discovery")
    graph.add_edge("discovery", "planner")
    graph.add_edge("planner", "csv_explorer")
    if include_synthesizer:
        graph.add_node("synthesizer", synthesizer_node)
        graph.add_edge("csv_explorer", "synthesizer")
        graph.add_edge("synthesizer", END)
    else:
        # AG-UI streams the synthesizer answer outside the graph.
        graph.add_edge("csv_explorer", END)
    return graph.compile()


def _load_and_prep(
    csv_bytes: bytes,
    *,
    column_config: list[dict[str, Any]] | None = None,
):
    raw = load_dataframe(csv_bytes)
    return prepare_dataframe(raw, column_config=column_config)


def _prepare_frames(
    frames: list[CsvFrameInput],
) -> tuple[dict[str, Any], list[FrameMeta]]:
    aliases = assign_aliases([f.filename for f in frames])
    dfs: dict[str, Any] = {}
    meta: list[FrameMeta] = []
    for alias, frame in zip(aliases, frames, strict=True):
        df, prep_profile = _load_and_prep(
            frame.csv_bytes, column_config=frame.column_config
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
) -> CsvQAState:
    asked = [q.strip() for q in (asked_questions or []) if q and str(q).strip()]
    current = question.strip()
    if current and current not in asked:
        asked = [*asked, current]
    primary = frame_metas[0]
    return {
        "question": current,
        "document_id": str(primary.get("document_id") or ""),
        "filename": str(primary.get("filename") or ""),
        "profile": primary.get("profile") or primary.get("prep_profile") or {},
        "prep_profile": primary.get("prep_profile") or {},
        "frames": frame_metas,
        "asked_questions": asked,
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
) -> CsvQAState:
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
    )
    app = build_csv_qa_graph(dfs)
    return app.invoke(initial)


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
) -> Iterator[tuple[str, CsvQAState]]:
    """Yield (node_name, state_update) pairs, then a final ('__end__', full_state)."""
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
    )
    app = build_csv_qa_graph(dfs, include_synthesizer=include_synthesizer)
    merged: CsvQAState = dict(initial)
    for update in app.stream(initial, stream_mode="updates"):
        for node_name, node_state in update.items():
            merged = {**merged, **node_state}
            yield node_name, dict(node_state)
    yield "__end__", merged
