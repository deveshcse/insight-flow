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
from app.connectors.pandas_explorer import load_dataframe, schema_from_dataframe


def build_csv_qa_graph(df):
    graph = StateGraph(CsvQAState)
    graph.add_node("discovery", discovery_node)
    graph.add_node("planner", planner_node)
    graph.add_node(
        "csv_explorer",
        lambda state: csv_explorer_node(state, df=df),
    )
    graph.add_node("synthesizer", synthesizer_node)

    graph.add_edge(START, "discovery")
    graph.add_edge("discovery", "planner")
    graph.add_edge("planner", "csv_explorer")
    graph.add_edge("csv_explorer", "synthesizer")
    graph.add_edge("synthesizer", END)
    return graph.compile()


def _initial_state(
    *,
    question: str,
    document_id: UUID,
    filename: str,
    profile: dict[str, Any] | None,
    df,
) -> CsvQAState:
    live_schema = schema_from_dataframe(df)
    return {
        "question": question.strip(),
        "document_id": str(document_id),
        "filename": filename,
        "profile": profile
        or {
            "columns": [
                {"name": c["name"], "dtype": c["dtype"]} for c in live_schema
            ],
            "row_count": int(len(df)),
            "column_count": len(live_schema),
            "sample_rows": df.head(5)
            .where(df.head(5).notna(), None)
            .to_dict(orient="records"),
        },
        "steps": [],
    }


def run_csv_qa(
    *,
    question: str,
    document_id: UUID,
    filename: str,
    profile: dict[str, Any] | None,
    csv_bytes: bytes,
) -> CsvQAState:
    df = load_dataframe(csv_bytes)
    initial = _initial_state(
        question=question,
        document_id=document_id,
        filename=filename,
        profile=profile,
        df=df,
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
) -> Iterator[tuple[str, CsvQAState]]:
    """Yield (node_name, state_update) pairs, then a final ('__end__', full_state)."""
    df = load_dataframe(csv_bytes)
    initial = _initial_state(
        question=question,
        document_id=document_id,
        filename=filename,
        profile=profile,
        df=df,
    )
    app = build_csv_qa_graph(df)
    merged: CsvQAState = dict(initial)
    for update in app.stream(initial, stream_mode="updates"):
        for node_name, node_state in update.items():
            merged = {**merged, **node_state}
            yield node_name, dict(node_state)
    yield "__end__", merged
