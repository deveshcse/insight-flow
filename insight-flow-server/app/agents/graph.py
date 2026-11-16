"""Compile and run the CSV Q&A LangGraph workflow."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.agents.nodes import (
    analyst_node,
    discovery_node,
    planner_node,
    synthesizer_node,
)
from app.agents.state import CsvQAState
from app.connectors.csv_connector import CsvConnector


def build_csv_qa_graph(connector: CsvConnector):
    graph = StateGraph(CsvQAState)
    graph.add_node("discovery", discovery_node)
    graph.add_node("planner", planner_node)
    graph.add_node(
        "sql_analyst",
        lambda state: analyst_node(state, connector=connector),
    )
    graph.add_node("synthesizer", synthesizer_node)

    graph.add_edge(START, "discovery")
    graph.add_edge("discovery", "planner")
    graph.add_edge("planner", "sql_analyst")
    graph.add_edge("sql_analyst", "synthesizer")
    graph.add_edge("synthesizer", END)
    return graph.compile()


def run_csv_qa(
    *,
    question: str,
    document_id: UUID,
    filename: str,
    profile: dict[str, Any] | None,
    csv_bytes: bytes,
) -> CsvQAState:
    with CsvConnector(csv_bytes) as connector:
        # Prefer live DuckDB schema when profile columns are missing.
        live_schema = connector.schema_summary()
        initial: CsvQAState = {
            "question": question.strip(),
            "document_id": str(document_id),
            "filename": filename,
            "profile": profile
            or {
                "columns": [
                    {"name": c["name"], "dtype": c["dtype"]} for c in live_schema
                ],
                "row_count": None,
                "column_count": len(live_schema),
                "sample_rows": [],
            },
            "steps": [],
        }
        app = build_csv_qa_graph(connector)
        return app.invoke(initial)
