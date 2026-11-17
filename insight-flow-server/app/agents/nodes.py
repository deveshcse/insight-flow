"""CSV Q&A graph nodes (LLM only where reasoning is needed)."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any, Literal

import pandas as pd
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agents.chart_rules import charts_from_query_result, should_emit_charts
from app.agents.prompts import (
    CHART_PLANNER_SYSTEM,
    EXPLORER_SYSTEM,
    PLANNER_SYSTEM,
    SYNTHESIZER_SYSTEM,
)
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


class ChartsPayload(BaseModel):
    charts: list[ChartSpec] = Field(
        default_factory=list,
        description=(
            "Chart specs from the analysis result. REQUIRED when the result has "
            "2+ rows for show/compare/every/each/by/sorted/rank/trend questions. "
            "Empty only for single-number or schema-only answers."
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
            "description": c.get("description"),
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


def _chart_title(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 80:
        return cleaned.rstrip(".")
    return f"{cleaned[:77].rstrip()}..."


def _message_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                if block.get("text"):
                    parts.append(str(block["text"]))
            else:
                text = getattr(block, "text", None)
                if text:
                    parts.append(str(text))
        return "".join(parts)
    return str(content)


def _analysis_failed(state: CsvQAState) -> bool:
    return bool(state.get("error")) and not state.get("query_result")


def _error_answer(state: CsvQAState) -> str:
    profile = _active_profile(state)
    cols = [c.get("name") for c in (profile.get("columns") or []) if c.get("name")]
    answer = (
        "I could not complete the analysis for this question. "
        f"Error: {state.get('error')}"
    )
    if cols:
        answer += f" Available columns: {', '.join(str(c) for c in cols)}."
    return answer


def _synthesizer_messages(state: CsvQAState) -> list[BaseMessage]:
    profile = _active_profile(state)
    result = state.get("query_result") or {}
    return [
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
                            "description": c.get("description"),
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


_JSON_FENCE_RE = re.compile(r"```(?:json|JSON)?\s*[\s\S]*?```", re.MULTILINE)
_TRAILING_JSON_RE = re.compile(
    r"\n\s*\{\s*\"(?:type|suggestions|charts|title|series)\"[\s\S]*\}\s*$"
)


def sanitize_answer_text(text: str) -> str:
    """Drop chart/suggestion JSON the model sometimes appends to prose."""
    cleaned = _JSON_FENCE_RE.sub("", text or "")
    cleaned = _TRAILING_JSON_RE.sub("", cleaned)
    return cleaned.strip()


def _iter_without_json_fences(deltas: Iterator[str]) -> Iterator[str]:
    """Stream deltas while suppressing fenced ``` / ```json blocks."""
    buf = ""
    in_fence = False
    for delta in deltas:
        buf += delta
        while True:
            if not in_fence:
                idx = buf.find("```")
                if idx == -1:
                    if len(buf) > 2:
                        yield buf[:-2]
                        buf = buf[-2:]
                    break
                if idx:
                    yield buf[:idx]
                buf = buf[idx + 3 :]
                in_fence = True
                nl = buf.find("\n")
                if nl != -1:
                    buf = buf[nl + 1 :]
            else:
                idx = buf.find("```")
                if idx == -1:
                    if buf.endswith("``"):
                        buf = "``"
                    elif buf.endswith("`"):
                        buf = "`"
                    else:
                        buf = ""
                    break
                buf = buf[idx + 3 :].lstrip("\n")
                in_fence = False
    if not in_fence and buf.strip("`"):
        yield sanitize_answer_text(buf) if buf.strip().startswith("{") else buf


def iter_synthesizer_answer(state: CsvQAState) -> Iterator[str]:
    """Yield plain-text answer tokens from the synthesizer LLM."""
    if _analysis_failed(state):
        yield _error_answer(state)
        return

    llm = get_chat_model(temperature=0.2)

    def _raw() -> Iterator[str]:
        for chunk in llm.stream(_synthesizer_messages(state)):
            text = _message_text(getattr(chunk, "content", None))
            if text:
                yield text

    yield from _iter_without_json_fences(_raw())


def resolve_charts(state: CsvQAState) -> list[dict[str, Any]]:
    """Build charts one-shot: deterministic rules first, LLM fallback."""
    if _analysis_failed(state):
        return []

    question = str(state.get("question") or "")
    result = state.get("query_result") if isinstance(state.get("query_result"), dict) else None
    charts = charts_from_query_result(result, title=_chart_title(question))
    if charts:
        return charts
    if not should_emit_charts(question=question, query_result=result, existing=[]):
        return []

    profile = _active_profile(state)
    try:
        llm = get_chat_model(temperature=0)
        structured = llm.with_structured_output(ChartsPayload)
        payload: ChartsPayload = structured.invoke(
            [
                SystemMessage(content=CHART_PLANNER_SYSTEM),
                HumanMessage(
                    content=json.dumps(
                        {
                            "question": question,
                            "filename": state.get("filename"),
                            "result": result,
                            "warnings": profile.get("warnings") or [],
                        },
                        default=str,
                    )
                ),
            ]
        )
        return _normalize_charts(payload.charts)
    except Exception:  # noqa: BLE001
        return []


def _follow_up(state: CsvQAState, *, answer: str) -> dict[str, Any] | None:
    try:
        asked = [
            str(item).strip()
            for item in (state.get("asked_questions") or [])
            if str(item).strip()
        ]
        current = str(state.get("question") or "").strip()
        if current and current not in asked:
            asked = [*asked, current]
        return suggest_follow_up(
            filename=str(state.get("filename") or ""),
            profile=_active_profile(state),
            question=current,
            answer=answer,
            asked=asked,
        )
    except Exception:  # noqa: BLE001
        return None


def synthesizer_node(state: CsvQAState) -> dict[str, Any]:
    """Non-streaming synthesizer (used by invoke / ask). Text streams when AG-UI runs."""
    answer_text = sanitize_answer_text("".join(iter_synthesizer_answer(state)))
    charts = resolve_charts(state)
    next_question = _follow_up(state, answer=answer_text)
    detail = (
        "Reported analysis error"
        if _analysis_failed(state)
        else (
            f"Final answer ready · {len(charts)} chart(s)"
            if charts
            else "Final answer ready"
        )
    )
    return {
        "answer": answer_text or "No answer was produced.",
        "charts": charts,
        "next_question": next_question,
        "steps": _append_step(
            state.get("steps"),
            agent="synthesizer",
            status="completed",
            detail=detail,
        ),
    }