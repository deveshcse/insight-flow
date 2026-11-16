"""CSV Q&A graph nodes (LLM only where reasoning is needed)."""

from __future__ import annotations

import json
from typing import Any, Literal

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agents.state import AgentStep, CsvQAState
from app.connectors.pandas_explorer import (
    PandasExplorerError,
    execute_pandas_code,
)
from app.llm.provider import get_chat_model


class AnalysisPlan(BaseModel):
    steps: list[str] = Field(
        description="Ordered analytical steps to answer the question"
    )


class PandasAnalysis(BaseModel):
    code: str = Field(
        description=(
            "Python code that analyzes the DataFrame `df` using pandas (`pd`). "
            "Assign the final tabular answer payload to a variable named `result`. "
            "Do not import modules, plot, or use file/network APIs."
        )
    )
    rationale: str = Field(description="Brief reason for this analysis")


class ChartSpec(BaseModel):
    type: Literal["bar", "line", "area", "pie", "table"] = Field(
        description="Chart type for the frontend renderer"
    )
    title: str | None = Field(default=None, description="Optional chart title")
    x_key: str | None = Field(
        default=None, description="Category / x-axis field name in data rows"
    )
    y_keys: list[str] = Field(
        default_factory=list,
        description="Numeric series keys for bar/line/area charts",
    )
    name_key: str | None = Field(
        default=None, description="Label field for pie charts (defaults to x_key)"
    )
    value_key: str | None = Field(
        default=None, description="Value field for pie charts"
    )
    data: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Row objects the frontend will plot (max ~50 rows)",
    )


class FinalAnswer(BaseModel):
    answer: str = Field(
        description="Clear natural-language answer; do not describe ASCII charts"
    )
    charts: list[ChartSpec] = Field(
        default_factory=list,
        description=(
            "Zero or more chart specs derived from the analysis result. "
            "Include charts when the user asks for graphs/visuals or when "
            "the result is naturally visual (comparisons, trends, breakdowns)."
        ),
    )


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
                    "ordered analytical plan for pandas DataFrame analysis. "
                    "If the user wants charts/graphs, plan to compute tabular "
                    "aggregations suitable for frontend charting — never plan "
                    "matplotlib/seaborn plots. "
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
        steps = ["Inspect schema", "Analyze with pandas", "Summarize findings"]
    return {
        "plan_steps": steps,
        "steps": _append_step(
            state.get("steps"),
            agent="planner",
            status="completed",
            detail=f"{len(steps)} step(s)",
        ),
    }


def csv_explorer_node(state: CsvQAState, *, df: pd.DataFrame) -> dict[str, Any]:
    llm = get_chat_model(temperature=0)
    schema = state.get("schema_columns") or []
    structured = llm.with_structured_output(PandasAnalysis)
    try:
        analysis: PandasAnalysis = structured.invoke(
            [
                SystemMessage(
                    content=(
                        "You are the CSV Explorer for InsightFlow. "
                        "Write short pandas code that analyzes DataFrame `df`. "
                        "You may use `pd` (pandas). Assign the final value to `result`. "
                        "CRITICAL: Never plot. Do not call .plot, .hist, matplotlib, "
                        "seaborn, or any visualization API. "
                        "Return clean tabular data (DataFrame/Series/dict/list) that "
                        "the frontend can chart. Prefer groupby/agg/value_counts/"
                        "describe/filters. Use only columns from the provided schema. "
                        "No imports, no file or network access, no dunder attributes."
                    )
                ),
                HumanMessage(
                    content=json.dumps(
                        {
                            "question": state.get("question"),
                            "plan": state.get("plan_steps") or [],
                            "schema": schema,
                            "dataframe": {
                                "row_count": int(len(df)),
                                "column_count": int(df.shape[1]),
                            },
                        },
                        default=str,
                    )
                ),
            ]
        )
        result = execute_pandas_code(df, analysis.code)
        return {
            "explorer_code": result["code"],
            "query_result": result,
            "error": "",
            "steps": _append_step(
                state.get("steps"),
                agent="csv_explorer",
                status="completed",
                detail=analysis.rationale or "Pandas analysis complete",
            ),
        }
    except (PandasExplorerError, Exception) as exc:  # noqa: BLE001
        return {
            "explorer_code": state.get("explorer_code") or "",
            "query_result": {},
            "error": str(exc),
            "steps": _append_step(
                state.get("steps"),
                agent="csv_explorer",
                status="failed",
                detail=str(exc),
            ),
        }


def _normalize_charts(charts: list[ChartSpec]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for chart in charts:
        payload = chart.model_dump()
        rows = payload.get("data") or []
        if not isinstance(rows, list):
            continue
        payload["data"] = rows[:50]
        if payload["type"] == "pie":
            if not payload.get("name_key"):
                payload["name_key"] = payload.get("x_key")
            if not payload.get("value_key") and payload.get("y_keys"):
                payload["value_key"] = payload["y_keys"][0]
        normalized.append(payload)
    return normalized


def synthesizer_node(state: CsvQAState) -> dict[str, Any]:
    if state.get("error") and not state.get("query_result"):
        answer = (
            "I could not complete the analysis for this question. "
            f"Error: {state.get('error')}"
        )
        return {
            "answer": answer,
            "charts": [],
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
                    "You are the Report Writer / Visualization planner for InsightFlow. "
                    "Answer the user's question using the pandas analysis result. "
                    "Be concise and factual. Do not invent numbers. "
                    "IMPORTANT: Never render charts yourself and never ask for "
                    "matplotlib. If charts/graphs are requested or useful, fill "
                    "`charts` with structured specs using ONLY data present in the "
                    "analysis result (copy real values into chart.data rows). "
                    "Prefer bar for comparisons, line/area for trends, pie for "
                    "simple share breakdowns, table for raw grids. "
                    "Keep each chart.data to at most 50 rows."
                )
            ),
            HumanMessage(
                content=json.dumps(
                    {
                        "question": state.get("question"),
                        "filename": state.get("filename"),
                        "plan": state.get("plan_steps") or [],
                        "code": state.get("explorer_code"),
                        "result": result,
                        "error": state.get("error") or None,
                    },
                    default=str,
                )
            ),
        ]
    )
    charts = _normalize_charts(final.charts)
    return {
        "answer": final.answer.strip(),
        "charts": charts,
        "steps": _append_step(
            state.get("steps"),
            agent="synthesizer",
            status="completed",
            detail=(
                f"Final answer ready · {len(charts)} chart(s)"
                if charts
                else "Final answer ready"
            ),
        ),
    }
