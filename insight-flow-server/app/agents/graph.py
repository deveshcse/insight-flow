"""Compile and run the CSV Q&A LangGraph workflow."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.agents.nodes import (
    csv_explorer_node,
    discovery_node,
    planner_node,
    synthesizer_node,
)
from app.agents.state import CsvQAState
from app.connectors.csv_prep import prepare_dataframe
from app.connectors.pandas_explorer import load_dataframe


def build_csv_qa_graph(df, *, include_synthesizer: bool = True):
    graph = StateGraph(CsvQAState)
    graph.add_node("discovery", discovery_node)
    graph.add_node("planner", planner_node)
    graph.add_node(
        "csv_explorer",
        lambda state: csv_explorer_node(state, df=df),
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


def _initial_state(
    *,
    question: str,
    document_id: UUID,
    filename: str,
    prep_profile: dict[str, Any],
    stored_profile: dict[str, Any] | None,
    asked_questions: list[str] | None = None,
) -> CsvQAState:
    asked = [q.strip() for q in (asked_questions or []) if q and str(q).strip()]
    current = question.strip()
    if current and current not in asked:
        asked = [*asked, current]
    return {
        "question": current,
        "document_id": str(document_id),
        "filename": filename,
        "profile": stored_profile or prep_profile,
        "prep_profile": prep_profile,
        "asked_questions": asked,
        "steps": [],
    }


def _load_and_prep(
    csv_bytes: bytes,
    *,
    column_config: list[dict[str, Any]] | None = None,
):
    raw = load_dataframe(csv_bytes)
    return prepare_dataframe(raw, column_config=column_config)


def run_csv_qa(
    *,
    question: str,
    document_id: UUID,
    filename: str,
    profile: dict[str, Any] | None,
    csv_bytes: bytes,
    column_config: list[dict[str, Any]] | None = None,
    asked_questions: list[str] | None = None,
) -> CsvQAState:
    df, prep_profile = _load_and_prep(csv_bytes, column_config=column_config)
    initial = _initial_state(
        question=question,
        document_id=document_id,
        filename=filename,
        prep_profile=prep_profile,
        stored_profile=profile,
        asked_questions=asked_questions,
    )
    app = build_csv_qa_graph(df)
    return app.invoke(initial)


def stream_csv_qa(
    *,
    question: str,
    document_id: UUID,
    filename: str,
    profile: dict[str, Any] | None,
    csv_bytes: bytes,
    column_config: list[dict[str, Any]] | None = None,
    asked_questions: list[str] | None = None,
    include_synthesizer: bool = True,
) -> Iterator[tuple[str, CsvQAState]]:
    """Yield (node_name, state_update) pairs, then a final ('__end__', full_state)."""
    df, prep_profile = _load_and_prep(csv_bytes, column_config=column_config)
    initial = _initial_state(
        question=question,
        document_id=document_id,
        filename=filename,
        prep_profile=prep_profile,
        stored_profile=profile,
        asked_questions=asked_questions,
    )
    app = build_csv_qa_graph(df, include_synthesizer=include_synthesizer)
    merged: CsvQAState = dict(initial)
    for update in app.stream(initial, stream_mode="updates"):
        for node_name, node_state in update.items():
            merged = {**merged, **node_state}
            yield node_name, dict(node_state)
    yield "__end__", merged
