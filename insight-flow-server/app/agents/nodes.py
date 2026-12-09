"""CSV Q&A graph nodes (LLM only where reasoning is needed)."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any, Literal

import pandas as pd
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.types import interrupt
from langsmith import traceable
from pydantic import BaseModel, Field

from app.agents.chart_rules import (
    charts_from_query_result,
    should_emit_charts,
    stamp_chart_ids,
)
from app.agents.frames import frames_catalog, resolve_used_documents
from app.agents.llm_payloads import (
    DATA_HANDLING_CHARS,
    slim_code,
    slim_dq_report,
    slim_query_result,
    truncate_text,
)
from app.agents.prompts import (
    CHART_PLANNER_SYSTEM,
    CRITIC_SYSTEM,
    EXPLORER_SYSTEM,
    PLANNER_SYSTEM,
    SYNTHESIZER_SYSTEM,
)
from app.agents.state import AgentStep, CsvQAState
from app.agents.suggestions import suggest_follow_up
from app.connectors.pandas_explorer import (
    PandasExplorerError,
    execute_pandas_code,
    lint_boolean_dataframe_context,
)
from app.observability.tracing import redact_trace_inputs
from app.connectors.quality.pipeline import format_quality_summary
from app.core.config import get_settings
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


class CriticVerdict(BaseModel):
    ok: bool = Field(
        description="True when the analysis is good enough to write the answer"
    )
    issues: list[str] = Field(
        default_factory=list,
        description="Concrete verification problems (empty when ok)",
    )
    notes: str = Field(
        default="",
        description="Short notes for the report writer (findings vs caveats)",
    )
    revision_hint: str | None = Field(
        default=None,
        description=(
            "If ok is false and a pandas redo would help, one concrete explorer "
            "hint; otherwise null"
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


def _frame_metas(state: CsvQAState) -> list[dict[str, Any]]:
    frames = state.get("frames") or []
    if frames:
        return list(frames)
    profile = _active_profile(state)
    return [
        {
            "document_id": state.get("document_id"),
            "filename": state.get("filename"),
            "alias": "df",
            "profile": state.get("profile") or profile,
            "prep_profile": profile,
        }
    ]


def discovery_node(state: CsvQAState) -> dict[str, Any]:
    """Use STEP 0 prep profile(s) as discovery output."""
    frames = _frame_metas(state)
    schema_columns: list[dict[str, str]] = []
    details: list[str] = []
    enriched_frames: list[dict[str, Any]] = []

    for frame in frames:
        profile = frame.get("prep_profile") or frame.get("profile") or {}
        columns = profile.get("columns") or []
        frame_schema = [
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
        slim = [{"name": c["name"], "dtype": c["dtype"]} for c in frame_schema]
        for col in slim:
            schema_columns.append(
                {
                    "name": f"{frame.get('alias')}.{col['name']}"
                    if len(frames) > 1
                    else col["name"],
                    "dtype": col["dtype"],
                }
            )
        shape = profile.get("shape") or [
            profile.get("row_count"),
            profile.get("column_count", len(slim)),
        ]
        warn_n = len(profile.get("warnings") or [])
        dq = profile.get("data_quality_report") or {}
        status = str(
            profile.get("analysis_status") or dq.get("analysis_status") or "ready"
        )
        dq_summary = format_quality_summary(dq)
        details.append(
            f"{frame.get('filename')} ({frame.get('alias')}): "
            f"{shape[0]}×{shape[1]} · status={status} · "
            f"{warn_n} warning(s) — {dq_summary}"
        )
        enriched_frames.append(
            {
                **frame,
                "schema_columns": slim,
            }
        )

    detail = " · ".join(details) if details else "No frames"
    if len(details) > 1:
        detail = f"{len(details)} files · " + detail

    statuses = [
        str(
            (f.get("prep_profile") or f.get("profile") or {}).get("analysis_status")
            or "ready"
        )
        for f in enriched_frames
    ]
    # Multi-file: blocked only when every frame is blocked.
    if statuses and all(s == "blocked" for s in statuses):
        overall = "blocked"
    elif any(s == "partial" for s in statuses) or (
        any(s == "blocked" for s in statuses)
        and any(s in {"ready", "partial"} for s in statuses)
    ):
        overall = "partial"
    else:
        overall = "ready"

    handling_bits = []
    for f in enriched_frames:
        p = f.get("prep_profile") or f.get("profile") or {}
        if p.get("data_handling"):
            handling_bits.append(str(p["data_handling"]))

    out: dict[str, Any] = {
        "frames": enriched_frames,
        "schema_columns": schema_columns,
        "analysis_status": overall,
        "data_handling": " ".join(handling_bits)[:2000],
        "steps": _append_step(
            state.get("steps"),
            agent="discovery",
            status="completed",
            detail=detail[:240],
        ),
    }
    if overall == "blocked":
        out["error"] = (
            "STEP 0 file profile blocked analysis — file shape is not safely usable."
        )
        out["query_result"] = {}
    return out


def route_after_discovery(state: CsvQAState) -> str:
    """Skip planner/explorer when every attached file is blocked."""
    status = str(state.get("analysis_status") or "")
    if status == "blocked":
        return "synthesizer"
    frames = _frame_metas(state)
    if frames and all(
        str(
            (f.get("prep_profile") or f.get("profile") or {}).get("analysis_status")
            or "ready"
        )
        == "blocked"
        for f in frames
    ):
        return "synthesizer"
    return "planner"


def planner_node(state: CsvQAState) -> dict[str, Any]:
    llm = get_chat_model(temperature=0.1)
    frames = _frame_metas(state)
    structured = llm.with_structured_output(AnalysisPlan)
    plan: AnalysisPlan = structured.invoke(
        [
            SystemMessage(content=PLANNER_SYSTEM),
            HumanMessage(
                content=json.dumps(
                    {
                        "question": state.get("question"),
                        "filename": state.get("filename"),
                        "frames": frames_catalog(frames),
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


def estimate_analysis_scope(state: CsvQAState) -> dict[str, Any]:
    """Deterministic scope estimate from STEP 0 profiles (never invent rows)."""
    frames = _frame_metas(state)
    files: list[dict[str, Any]] = []
    total_rows = 0
    for frame in frames:
        profile = frame.get("prep_profile") or frame.get("profile") or {}
        shape = profile.get("shape") or [
            profile.get("row_count"),
            profile.get("column_count"),
        ]
        rows = 0
        cols = 0
        if isinstance(shape, (list, tuple)) and shape:
            try:
                rows = int(shape[0] or 0)
            except (TypeError, ValueError):
                rows = 0
            if len(shape) > 1:
                try:
                    cols = int(shape[1] or 0)
                except (TypeError, ValueError):
                    cols = 0
        if not rows:
            try:
                rows = int(profile.get("row_count") or 0)
            except (TypeError, ValueError):
                rows = 0
        total_rows += max(rows, 0)
        files.append(
            {
                "filename": frame.get("filename"),
                "alias": frame.get("alias"),
                "estimated_rows": rows,
                "estimated_columns": cols,
            }
        )
    return {
        "estimated_rows": total_rows,
        "file_count": len(files),
        "files": files,
        "plan_steps": list(state.get("plan_steps") or []),
    }


def approval_gate_node(state: CsvQAState) -> dict[str, Any]:
    """HITL gate before csv_explorer when estimated scope exceeds threshold."""
    settings = get_settings()
    scope = estimate_analysis_scope(state)
    estimated_rows = int(scope.get("estimated_rows") or 0)
    threshold = int(settings.hitl_row_threshold)
    hitl_on = bool(settings.hitl_enabled)
    needs_approval = hitl_on and estimated_rows >= threshold
    dq_warnings: list[str] = []
    for frame in _frame_metas(state):
        profile = frame.get("prep_profile") or frame.get("profile") or {}
        dq = profile.get("data_quality_report") or {}
        for w in dq.get("warnings") or []:
            dq_warnings.append(str(w))
        for issue in dq.get("deferred") or []:
            dq_warnings.append(
                f"Deferred quality issue: {issue.get('kind')} "
                f"(risk={issue.get('risk')}, confidence={issue.get('confidence')})"
            )
    dq_note = ""
    if dq_warnings:
        dq_note = " Data-quality notes: " + "; ".join(dq_warnings[:3])

    request = {
        "action": "approve_analysis",
        "reason": "approval_required",
        "title": "Approve analysis run",
        "message": (
            f"Analysis is ready to run on about {estimated_rows:,} profiled "
            f"row(s) across {scope.get('file_count', 0)} file(s). "
            "Approve to continue, or cancel."
            f"{dq_note}"
        ),
        "estimated_rows": estimated_rows,
        "threshold": threshold,
        "files": scope.get("files") or [],
        "plan_steps": scope.get("plan_steps") or [],
        "data_quality_warnings": dq_warnings[:10],
    }

    if not needs_approval or state.get("auto_approve_hitl"):
        detail = (
            "Auto-approved (blocking ask path)"
            if state.get("auto_approve_hitl")
            else (
                f"Skipped — {estimated_rows:,} rows under threshold "
                f"({threshold:,})"
                if hitl_on
                else "HITL disabled"
            )
        )
        return {
            "hitl_required": False,
            "hitl_approved": True,
            "hitl_request": request,
            "steps": _append_step(
                state.get("steps"),
                agent="approval_gate",
                status="completed",
                detail=detail,
            ),
        }

    decision = interrupt(request)
    approved = False
    if isinstance(decision, dict):
        if decision.get("cancelled") is True:
            approved = False
        elif "approved" in decision:
            approved = bool(decision.get("approved"))
        else:
            approved = str(decision.get("status") or "").lower() == "resolved"
    elif isinstance(decision, bool):
        approved = decision

    if not approved:
        return {
            "hitl_required": True,
            "hitl_approved": False,
            "hitl_request": request,
            "error": "Analysis cancelled by user before execution.",
            "query_result": {},
            "steps": _append_step(
                state.get("steps"),
                agent="approval_gate",
                status="failed",
                detail="Cancelled by user",
            ),
        }

    return {
        "hitl_required": True,
        "hitl_approved": True,
        "hitl_request": request,
        "error": "",
        "steps": _append_step(
            state.get("steps"),
            agent="approval_gate",
            status="completed",
            detail=f"Approved · ~{estimated_rows:,} rows",
        ),
    }


def csv_explorer_node(
    state: CsvQAState, *, dfs: dict[str, pd.DataFrame]
) -> dict[str, Any]:
    if state.get("hitl_approved") is False:
        return {
            "explorer_code": state.get("explorer_code") or "",
            "filters_used": state.get("filters_used") or [],
            "query_result": {},
            "used_documents": state.get("used_documents") or [],
            "error": state.get("error")
            or "Analysis cancelled by user before execution.",
            "steps": _append_step(
                state.get("steps"),
                agent="csv_explorer",
                status="failed",
                detail="Skipped — approval denied",
            ),
        }

    llm = get_chat_model(temperature=0)
    frames = _frame_metas(state)
    primary_alias = str(frames[0].get("alias") or "df") if frames else "df"
    structured = llm.with_structured_output(PandasAnalysis)
    dataframe_info = {
        alias: {
            "row_count": int(len(frame)),
            "column_count": int(frame.shape[1]),
            "columns": [str(c) for c in frame.columns],
        }
        for alias, frame in dfs.items()
    }
    payload: dict[str, Any] = {
        "question": state.get("question"),
        "plan": state.get("plan_steps") or [],
        "frames": frames_catalog(frames),
        "dataframes": dataframe_info,
    }
    hint = (state.get("critic_revision_hint") or "").strip()
    if hint:
        payload["critic_feedback"] = truncate_text(hint, 1_200)
        payload["revision_pass"] = int(state.get("critic_pass") or 0)

    max_retries = max(0, int(get_settings().explorer_max_retries))
    steps = list(state.get("steps") or [])
    last_code = ""
    last_filters: list[str] = []
    last_error = ""

    for attempt in range(max_retries + 1):
        try:
            analysis: PandasAnalysis = structured.invoke(
                [
                    SystemMessage(content=EXPLORER_SYSTEM),
                    HumanMessage(content=json.dumps(payload, default=str)),
                ]
            )
            last_code = analysis.code
            last_filters = list(analysis.filters_used or [])
            bool_hint = lint_boolean_dataframe_context(analysis.code)
            if bool_hint:
                raise PandasExplorerError(bool_hint)
            result = execute_pandas_code(
                dfs, analysis.code, primary_alias=primary_alias
            )
            detail = analysis.rationale or "Pandas analysis complete"
            if analysis.filters_used:
                detail = (
                    f"{detail} · filters: {', '.join(analysis.filters_used[:5])}"
                )
            if attempt:
                detail = f"{detail} · recovered after {attempt} retry(ies)"
            used = resolve_used_documents(
                frames=frames,
                explorer_code=result["code"],
                filters_used=analysis.filters_used,
            )
            return {
                "explorer_code": result["code"],
                "filters_used": last_filters,
                "query_result": result,
                "used_documents": used,
                "error": "",
                "steps": _append_step(
                    steps,
                    agent="csv_explorer",
                    status="completed",
                    detail=detail,
                ),
            }
        except (PandasExplorerError, Exception) as exc:  # noqa: BLE001
            last_error = str(exc)
            steps = _append_step(
                steps,
                agent="csv_explorer",
                status="retry" if attempt < max_retries else "failed",
                detail=(
                    f"Attempt {attempt + 1}/{max_retries + 1} failed: {last_error}"
                )[:240],
            )
            if attempt >= max_retries:
                break
            payload = {
                **payload,
                "previous_code": slim_code(last_code),
                "sandbox_error": truncate_text(last_error, 1_200),
                "repair_pass": attempt + 1,
                "repair_hint": (
                    truncate_text(last_error, 800)
                    if last_error.startswith("AST lint:")
                    else (
                        "Fix the traceback. Do not use DataFrame/Series in "
                        "boolean context; assign a clear `result`."
                    )
                ),
            }

    return {
        "explorer_code": last_code or state.get("explorer_code") or "",
        "filters_used": last_filters or state.get("filters_used") or [],
        "query_result": {},
        "used_documents": state.get("used_documents") or [],
        "error": last_error,
        "steps": steps
        if steps != list(state.get("steps") or [])
        else _append_step(
            state.get("steps"),
            agent="csv_explorer",
            status="failed",
            detail=last_error,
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
    return stamp_chart_ids(normalized)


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
    handling = (
        state.get("data_handling")
        or profile.get("data_handling")
        or (profile.get("data_quality_report") or {}).get("data_handling")
        or ""
    )
    cols = [c.get("name") for c in (profile.get("columns") or []) if c.get("name")]
    parts: list[str] = []
    if handling:
        parts.append(str(handling).strip())
    status = str(state.get("analysis_status") or profile.get("analysis_status") or "")
    if status == "blocked":
        parts.append(
            "I did not run aggregations because STEP 0 marked this file as not "
            "safely analyzable."
        )
    else:
        parts.append(
            "I could not complete the analysis for this question. "
            f"Error: {state.get('error')}"
        )
    if cols:
        parts.append(f"Available columns: {', '.join(str(c) for c in cols)}.")
    return " ".join(parts)


def critic_node(state: CsvQAState) -> dict[str, Any]:
    """Verify explorer output before synthesis; may request one revision."""
    pass_n = int(state.get("critic_pass") or 0) + 1
    if state.get("hitl_approved") is False:
        return {
            "critic_ok": False,
            "critic_issues": ["User cancelled before analysis ran"],
            "critic_notes": "Analysis was cancelled at the approval gate.",
            "critic_revision_hint": None,
            "critic_pass": pass_n,
            "steps": _append_step(
                state.get("steps"),
                agent="critic",
                status="completed",
                detail="Skipped — cancelled",
            ),
        }

    if _analysis_failed(state):
        # Fail closed — no structural re-profile / explorer retry loops.
        return {
            "critic_ok": False,
            "critic_issues": [str(state.get("error") or "Analysis failed")],
            "critic_notes": "Explorer did not produce a usable result.",
            "critic_revision_hint": None,
            "critic_pass": pass_n,
            "steps": _append_step(
                state.get("steps"),
                agent="critic",
                status="completed",
                detail="Failed analysis — no retry",
            ),
        }

    llm = get_chat_model(temperature=0)
    structured = llm.with_structured_output(CriticVerdict)
    try:
        verdict: CriticVerdict = structured.invoke(
            [
                SystemMessage(content=CRITIC_SYSTEM),
                HumanMessage(
                    content=json.dumps(
                        {
                            "question": state.get("question"),
                            "plan": state.get("plan_steps") or [],
                            "code": slim_code(state.get("explorer_code")),
                            "filters_used": state.get("filters_used") or [],
                            "result": slim_query_result(
                                state.get("query_result") or {}
                            ),
                            "error": truncate_text(
                                state.get("error") or "", 800
                            )
                            or None,
                            "frames": frames_catalog(_frame_metas(state)),
                            "data_quality_report": slim_dq_report(
                                _active_profile(state).get("data_quality_report")
                                or {}
                            ),
                            "critic_pass": pass_n,
                        },
                        default=str,
                    )
                ),
            ]
        )
    except Exception as exc:  # noqa: BLE001
        return {
            "critic_ok": True,
            "critic_issues": [],
            "critic_notes": f"Critic unavailable ({exc}); proceeding.",
            "critic_revision_hint": None,
            "critic_pass": pass_n,
            "steps": _append_step(
                state.get("steps"),
                agent="critic",
                status="completed",
                detail="Bypassed — critic error",
            ),
        }

    max_rev = get_settings().critic_max_revisions
    hint = (verdict.revision_hint or "").strip() or None
    if verdict.ok:
        hint = None
    elif pass_n > max_rev:
        hint = None

    detail = (
        "Verified OK"
        if verdict.ok
        else (
            f"Issues · revision requested"
            if hint
            else f"Issues · continuing ({len(verdict.issues)} flag(s))"
        )
    )
    return {
        "critic_ok": bool(verdict.ok),
        "critic_issues": list(verdict.issues or []),
        "critic_notes": (verdict.notes or "").strip(),
        "critic_revision_hint": hint,
        "critic_pass": pass_n,
        "steps": _append_step(
            state.get("steps"),
            agent="critic",
            status="completed",
            detail=detail,
        ),
    }


def route_after_critic(state: CsvQAState) -> str:
    """Send explorer back once when critic requests a concrete revision."""
    if state.get("hitl_approved") is False:
        return "end"
    hint = (state.get("critic_revision_hint") or "").strip()
    pass_n = int(state.get("critic_pass") or 0)
    max_rev = get_settings().critic_max_revisions
    if (
        state.get("critic_ok") is False
        and hint
        and pass_n <= max_rev
    ):
        return "csv_explorer"
    return "continue"


def _synthesizer_messages(state: CsvQAState) -> list[BaseMessage]:
    frames = _frame_metas(state)
    result = state.get("query_result") or {}
    used = state.get("used_documents") or resolve_used_documents(
        frames=frames,
        explorer_code=state.get("explorer_code"),
        filters_used=state.get("filters_used"),
    )
    return [
        SystemMessage(content=SYNTHESIZER_SYSTEM),
        HumanMessage(
            content=json.dumps(
                {
                    "question": state.get("question"),
                    "filename": state.get("filename"),
                    "frames": frames_catalog(frames),
                    "used_documents": used,
                    "plan": state.get("plan_steps") or [],
                    "code": slim_code(state.get("explorer_code")),
                    "result": slim_query_result(result),
                    "error": truncate_text(state.get("error") or "", 800)
                    or None,
                    "critic": {
                        "ok": state.get("critic_ok"),
                        "issues": (state.get("critic_issues") or [])[:12],
                        "notes": truncate_text(
                            state.get("critic_notes") or "", 600
                        ),
                    },
                    "analysis_status": state.get("analysis_status")
                    or _active_profile(state).get("analysis_status"),
                    "data_handling": truncate_text(
                        state.get("data_handling")
                        or _active_profile(state).get("data_handling")
                        or "",
                        DATA_HANDLING_CHARS,
                    ),
                    "include_data_handling": bool(
                        state.get("include_data_handling", True)
                    ),
                    "data_quality_report": slim_dq_report(
                        _active_profile(state).get("data_quality_report") or {}
                    ),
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


@traceable(
    name="synthesizer_stream",
    run_type="chain",
    process_inputs=redact_trace_inputs,
)
def iter_synthesizer_answer(state: CsvQAState) -> Iterator[str]:
    """Yield plain-text answer tokens from the synthesizer LLM."""
    status = str(state.get("analysis_status") or "")
    if status == "blocked" or (
        _analysis_failed(state) and status == "blocked"
    ):
        yield _error_answer(state)
        return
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
    charts = charts_from_query_result(
        result, title=_chart_title(question), question=question
    )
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
                            "result": slim_query_result(result),
                            "warnings": (profile.get("warnings") or [])[:12],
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
    used = state.get("used_documents") or resolve_used_documents(
        frames=_frame_metas(state),
        explorer_code=state.get("explorer_code"),
        filters_used=state.get("filters_used"),
    )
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
        "used_documents": used,
        "steps": _append_step(
            state.get("steps"),
            agent="synthesizer",
            status="completed",
            detail=detail,
        ),
    }