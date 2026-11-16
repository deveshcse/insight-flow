"""CSV Q&A graph nodes (LLM only where reasoning is needed)."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agents.state import AgentStep, CsvQAState
from app.connectors.csv_connector import CsvConnector, CsvConnectorError, TABLE_NAME
from app.llm.provider import get_chat_model


class AnalysisPlan(BaseModel):
    steps: list[str] = Field(
        description="Ordered analytical steps to answer the question"
    )


class SqlQuery(BaseModel):
    sql: str = Field(
        description=(
            f"A single DuckDB SELECT against table '{TABLE_NAME}'. "
            "Use only columns from the provided schema."
        )
    )
    rationale: str = Field(description="Brief reason for this query")


class FinalAnswer(BaseModel):
    answer: str = Field(description="Clear natural-language answer for the user")


def _append_step(
    steps: list[AgentStep] | None, *, agent: str, status: str, detail: str
) -> list[AgentStep]:
    next_steps = list(steps or [])
    next_steps.append({"agent": agent, "status": status, "detail": detail})
    return next_steps


def discovery_node(state: CsvQAState) -> dict[str, Any]:
    profile = state.get("profile") or {}
    columns = profile.get("columns") or []
    schema_columns = [
        {"name": str(c.get("name", "")), "dtype": str(c.get("dtype", "unknown"))}
        for c in columns
        if c.get("name")
    ]
    detail = (
        f"Found {profile.get('row_count', '?')} rows × "
        f"{profile.get('column_count', len(schema_columns))} columns"
    )
    return {
        "schema_columns": schema_columns,
        "steps": _append_step(
            state.get("steps"),
            agent="discovery",
            status="completed",
            detail=detail,
        ),
    }


def planner_node(state: CsvQAState) -> dict[str, Any]:
    llm = get_chat_model(temperature=0.1)
    schema = state.get("schema_columns") or []
    profile = state.get("profile") or {}
    sample_rows = profile.get("sample_rows") or []
    structured = llm.with_structured_output(AnalysisPlan)
    plan: AnalysisPlan = structured.invoke(
        [
            SystemMessage(
                content=(
                    "You are the Planner for InsightFlow. "
                    "Given a CSV schema and a user question, produce a short "
                    "ordered analytical plan. Prefer SQL-friendly steps. "
                    "Do not invent columns that are not in the schema."
                )
            ),
            HumanMessage(
                content=json.dumps(
                    {
                        "question": state.get("question"),
                        "filename": state.get("filename"),
                        "schema": schema,
                        "sample_rows": sample_rows[:5],
                    },
                    default=str,
                )
            ),
        ]
    )
    steps = [s.strip() for s in plan.steps if s and s.strip()]
    if not steps:
        steps = ["Inspect schema", "Query relevant rows", "Summarize findings"]
    return {
        "plan_steps": steps,
        "steps": _append_step(
            state.get("steps"),
            agent="planner",
            status="completed",
            detail=f"{len(steps)} step(s)",
        ),
    }


def analyst_node(state: CsvQAState, *, connector: CsvConnector) -> dict[str, Any]:
    llm = get_chat_model(temperature=0)
    schema = state.get("schema_columns") or []
    structured = llm.with_structured_output(SqlQuery)
    try:
        query: SqlQuery = structured.invoke(
            [
                SystemMessage(
                    content=(
                        "You are the SQL Analyst for InsightFlow. "
                        f"Write one DuckDB SELECT query against table `{TABLE_NAME}`. "
                        "Only SELECT. No DDL/DML. No multiple statements. "
                        "Use only listed columns. Prefer aggregates when asked for totals."
                    )
                ),
                HumanMessage(
                    content=json.dumps(
                        {
                            "question": state.get("question"),
                            "plan": state.get("plan_steps") or [],
                            "schema": schema,
                            "table": TABLE_NAME,
                        },
                        default=str,
                    )
                ),
            ]
        )
        result = connector.execute_sql(query.sql)
        return {
            "sql": result["sql"],
            "query_result": result,
            "error": "",
            "steps": _append_step(
                state.get("steps"),
                agent="sql_analyst",
                status="completed",
                detail=query.rationale or f"{result['row_count']} row(s)",
            ),
        }
    except (CsvConnectorError, Exception) as exc:  # noqa: BLE001
        return {
            "sql": getattr(exc, "sql", state.get("sql") or ""),
            "query_result": {},
            "error": str(exc),
            "steps": _append_step(
                state.get("steps"),
                agent="sql_analyst",
                status="failed",
                detail=str(exc),
            ),
        }


def synthesizer_node(state: CsvQAState) -> dict[str, Any]:
    if state.get("error") and not state.get("query_result"):
        answer = (
            "I could not complete the analysis for this question. "
            f"Error: {state.get('error')}"
        )
        return {
            "answer": answer,
            "steps": _append_step(
                state.get("steps"),
                agent="synthesizer",
                status="completed",
                detail="Reported analysis error",
            ),
        }

    llm = get_chat_model(temperature=0.2)
    structured = llm.with_structured_output(FinalAnswer)
    result = state.get("query_result") or {}
    final: FinalAnswer = structured.invoke(
        [
            SystemMessage(
                content=(
                    "You are the Report Writer for InsightFlow. "
                    "Answer the user's question using the SQL result. "
                    "Be concise and factual. Mention uncertainty if the result "
                    "looks incomplete. Do not invent numbers."
                )
            ),
            HumanMessage(
                content=json.dumps(
                    {
                        "question": state.get("question"),
                        "filename": state.get("filename"),
                        "plan": state.get("plan_steps") or [],
                        "sql": state.get("sql"),
                        "result": {
                            "columns": result.get("columns"),
                            "row_count": result.get("row_count"),
                            "rows": (result.get("rows") or [])[:50],
                            "truncated": result.get("truncated"),
                        },
                        "error": state.get("error") or None,
                    },
                    default=str,
                )
            ),
        ]
    )
    return {
        "answer": final.answer.strip(),
        "steps": _append_step(
            state.get("steps"),
            agent="synthesizer",
            status="completed",
            detail="Final answer ready",
        ),
    }
