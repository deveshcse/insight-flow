"""CSV Q&A graph nodes (LLM only where reasoning is needed)."""

from __future__ import annotations

import json
from typing import Any, Literal

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agents.chart_rules import charts_from_query_result, should_emit_charts
from app.agents.prompts import EXPLORER_SYSTEM, PLANNER_SYSTEM, SYNTHESIZER_SYSTEM
from app.agents.state import AgentStep, CsvQAState
from app.agents.suggestions import suggest_follow_up
from app.connectors.pandas_explorer import (
    PandasExplorerError,
    execute_pandas_code,
)
from app.llm.provider import get_chat_model


class AnalysisPlan(BaseModel):
    steps: list[str] = Field(
        description="Ordered analytical steps to answer the question"
    )
    assumptions: list[str] = Field(
        default_factory=list,
        description="Ambiguity choices, e.g. which column was taken as 'sales'",
    )


class PandasAnalysis(BaseModel):
    code: str = Field(
        description=(
            "Python code that analyzes the DataFrame `df` using pandas (`pd`), "
            "numpy (`np`), and `re` if needed. Assign the final tabular answer "
            "payload to `result`. Do not import modules or plot."
        )
    )
    rationale: str = Field(description="Brief reason for this analysis")
    filters_used: list[str] = Field(
        default_factory=list,
        description="Filters/columns intended (period, category, measure, etc.)",
    )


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
        description=(
            "Natural-language answer following the analyst answer format: "
            "lead with answer+units, then Based on line, then caveats. "
            "Do not describe ASCII charts or show code unless asked."
        )
    )
    charts: list[ChartSpec] = Field(
        default_factory=list,
        description=(
            "Chart specs from the analysis result. REQUIRED when the result has "
            "2+ rows for show/compare/every/each/by/sorted/rank/trend questions "
            "(e.g. profit margin of every industry). Use bar for sorted category "
            "comparisons. Empty only for single-number or schema-only answers."
        ),
    )


def _append_step(
    steps: list[AgentStep] | None, *, agent: str, status: str, detail: str
) -> list[AgentStep]:
    next_steps = list(steps or [])
    next_steps.append({"agent": agent, "status": status, "detail": detail})
    return next_steps


def _active_profile(state: CsvQAState) -> dict[str, Any]:
    return state.get("prep_profile") or state.get("profile") or {}


def discovery_node(state: CsvQAState) -> dict[str, Any]:
    """Use STEP 0 prep profile (already computed) as discovery output."""
    profile = _active_profile(state)
    columns = profile.get("columns") or []
    schema_columns = [
        {
            "name": str(c.get("name", "")),
            "dtype": str(c.get("dtype", "unknown")),
            "role": str(c.get("role", "")),
            "missing": c.get("missing"),
            "unique": c.get("unique"),
        }
        for c in columns
        if c.get("name")
    ]
    shape = profile.get("shape") or [
        profile.get("row_count"),
        profile.get("column_count", len(schema_columns)),
    ]
    warn_n = len(profile.get("warnings") or [])
    detail = f"Profiled {shape[0]}×{shape[1]} · {warn_n} warning(s)"
    return {
        "schema_columns": [
            {"name": c["name"], "dtype": c["dtype"]} for c in schema_columns
        ],
        "steps": _append_step(
            state.get("steps"),
            agent="discovery",
            status="completed",
            detail=detail,
        ),
    }


def planner_node(state: CsvQAState) -> dict[str, Any]:
    llm = get_chat_model(temperature=0.1)
    profile = _active_profile(state)
    structured = llm.with_structured_output(AnalysisPlan)
    plan: AnalysisPlan = structured.invoke(
        [
            SystemMessage(content=PLANNER_SYSTEM),
            HumanMessage(
                content=json.dumps(
                    {
                        "question": state.get("question"),
                        "filename": state.get("filename"),
                        "prep_profile": {
                            "shape": profile.get("shape"),
                            "duplicate_row_count": profile.get("duplicate_row_count"),
                            "notes": profile.get("notes") or [],
                            "warnings": profile.get("warnings") or [],
                            "long_format": profile.get("long_format"),
                            "columns": profile.get("columns") or [],
                            "sample_rows": (profile.get("sample_rows") or [])[:5],
                            "profile_text": profile.get("profile_text"),
                        },
                    },
                    default=str,
                )
            ),
        ]
    )
    steps = [s.strip() for s in plan.steps if s and s.strip()]
    if not steps:
        steps = [
            "Inspect STEP 0 profile and warnings",
            "Filter to relevant rows (exclude totals if needed)",
            "Aggregate with pandas",
            "Report answer with units and caveats",
        ]
    if plan.assumptions:
        steps.append("Assumptions: " + "; ".join(plan.assumptions))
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
    profile = _active_profile(state)
    structured = llm.with_structured_output(PandasAnalysis)
    try:
        analysis: PandasAnalysis = structured.invoke(
            [
                SystemMessage(content=EXPLORER_SYSTEM),
                HumanMessage(
                    content=json.dumps(
                        {
                            "question": state.get("question"),
                            "plan": state.get("plan_steps") or [],
                            "warnings": profile.get("warnings") or [],
                            "notes": profile.get("notes") or [],
                            "long_format": profile.get("long_format"),
                            "columns": profile.get("columns") or [],
                            "dataframe": {
                                "row_count": int(len(df)),
                                "column_count": int(df.shape[1]),
                                "columns": [str(c) for c in df.columns],
                            },
                        },
                        default=str,
                    )
                ),
            ]
        )
        result = execute_pandas_code(df, analysis.code)
        detail = analysis.rationale or "Pandas analysis complete"
        if analysis.filters_used:
            detail = f"{detail} · filters: {', '.join(analysis.filters_used[:5])}"
        return {
            "explorer_code": result["code"],
            "query_result": result,
            "error": "",
            "steps": _append_step(
                state.get("steps"),
                agent="csv_explorer",
                status="completed",
                detail=detail,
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
    profile = _active_profile(state)
    if state.get("error") and not state.get("query_result"):
        cols = [c.get("name") for c in (profile.get("columns") or []) if c.get("name")]
        answer = (
            "I could not complete the analysis for this question. "
            f"Error: {state.get('error')}"
        )
        if cols:
            answer += f" Available columns: {', '.join(str(c) for c in cols)}."
        return {
            "answer": answer,
            "charts": [],
            "next_question": None,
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
            SystemMessage(content=SYNTHESIZER_SYSTEM),
            HumanMessage(
                content=json.dumps(
                    {
                        "question": state.get("question"),
                        "filename": state.get("filename"),
                        "plan": state.get("plan_steps") or [],
                        "warnings": profile.get("warnings") or [],
                        "notes": profile.get("notes") or [],
                        "long_format": profile.get("long_format"),
                        "columns": [
                            {
                                "name": c.get("name"),
                                "dtype": c.get("dtype"),
                                "role": c.get("role"),
                            }
                            for c in (profile.get("columns") or [])
                        ],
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
    if should_emit_charts(
        question=str(state.get("question") or ""),
        query_result=result if isinstance(result, dict) else None,
        existing=charts,
    ):
        charts = charts_from_query_result(
            result if isinstance(result, dict) else None,
            title=_chart_title(str(state.get("question") or "")),
        )
    answer_text = final.answer.strip()
    next_question = None
    try:
        next_question = suggest_follow_up(
            filename=str(state.get("filename") or ""),
            profile=profile,
            question=str(state.get("question") or ""),
            answer=answer_text,
            asked=[str(state.get("question") or "")],
        )
    except Exception:  # noqa: BLE001
        next_question = None
    return {
        "answer": answer_text,
        "charts": charts,
        "next_question": next_question,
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


def _chart_title(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 80:
        return cleaned.rstrip(".")
    return f"{cleaned[:77].rstrip()}..."
