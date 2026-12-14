"""LLM chooses which analysis tool to run next (no fixed pipeline)."""

from __future__ import annotations

import json
from typing import Any, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agents.frames import frames_catalog
from app.agents.hitl import needs_hitl_interrupt
from app.agents.llm_payloads import slim_query_result, truncate_text
from app.agents.scope import frame_metas
from app.agents.state import CsvQAState
from app.llm.provider import get_chat_model

AgentAction = Literal[
    "plan_analysis",
    "pandas_explore",
    "critique_result",
    "done",
]

MAX_AGENT_ROUNDS = 8

AGENT_SYSTEM = """You orchestrate CSV analysis tools. Call only what is needed.
- plan_analysis: outline steps when the question needs multi-step work and no plan exists yet.
- pandas_explore: run sandboxed pandas to compute the answer (required for data questions).
- critique_result: verify a result only when it looks wrong, incomplete, or high-stakes; skip for simple lookups.
- done: ONLY when has_query_result is true, or explore already failed with error, or the user cancelled.
Never call done before pandas_explore has run for a data question.
Never call the same tool repeatedly without new critic feedback."""


class AgentDecision(BaseModel):
    action: AgentAction = Field(description="Next tool to run, or done")
    reason: str = Field(default="", description="Brief why this action")


def _append_silent(state: CsvQAState) -> dict[str, Any]:
    """Agent routing is internal — do not emit a user-facing step."""
    return {
        "agent_round": int(state.get("agent_round") or 0) + 1,
    }


def has_usable_query_result(state: CsvQAState) -> bool:
    """True when explorer returned a non-empty result payload."""
    query_result = state.get("query_result")
    if not isinstance(query_result, dict) or not query_result:
        return False
    nested = query_result.get("result")
    return nested is not None and nested != {}


def _force_explore_or_plan(*, has_plan: bool) -> AgentAction:
    return "pandas_explore" if has_plan else "plan_analysis"


def _normalize_agent_action(
    action: AgentAction,
    *,
    has_plan: bool,
    has_result: bool,
    has_error: bool,
    critic_hint: str,
    round_n: int,
) -> AgentAction:
    if action == "plan_analysis" and has_plan and not critic_hint:
        action = "pandas_explore" if not has_result else "done"
    if action == "critique_result" and not has_result:
        action = "pandas_explore" if not has_error else "done"
    if action == "pandas_explore" and has_result and not critic_hint:
        action = "done"
    # Never finish a data question without explore output or a hard error.
    if action == "done" and not has_result and not has_error:
        if round_n >= MAX_AGENT_ROUNDS:
            return "done"
        return _force_explore_or_plan(has_plan=has_plan)
    return action


def agent_node(state: CsvQAState) -> dict[str, Any]:
    round_n = int(state.get("agent_round") or 0)
    has_plan = bool(state.get("plan_steps"))
    has_result = has_usable_query_result(state)
    has_error = bool(state.get("error")) and not has_result
    critic_hint = (state.get("critic_revision_hint") or "").strip()

    if state.get("hitl_approved") is False:
        return {**_append_silent(state), "agent_action": "done"}
    if round_n >= MAX_AGENT_ROUNDS:
        # Soft-stop only after explore was attempted (result or error).
        if has_result or has_error:
            return {**_append_silent(state), "agent_action": "done"}
        return {
            **_append_silent(state),
            "agent_action": _force_explore_or_plan(has_plan=has_plan),
        }

    llm = get_chat_model(temperature=0)
    structured = llm.with_structured_output(AgentDecision)
    payload = {
        "question": state.get("question"),
        "frames": frames_catalog(frame_metas(state)),
        "has_plan": has_plan,
        "plan_steps": state.get("plan_steps") or [],
        "has_query_result": has_result,
        "query_result_preview": slim_query_result(state.get("query_result") or {}),
        "error": truncate_text(state.get("error") or "", 400) or None,
        "critic_ok": state.get("critic_ok"),
        "critic_issues": state.get("critic_issues") or [],
        "critic_revision_hint": critic_hint or None,
        "agent_round": round_n,
        "guidance": (
            "No result yet — call pandas_explore (or plan_analysis first if needed). "
            "Do not call done."
            if not has_plan and not has_result
            else (
                "Critic requested a redo — call pandas_explore."
                if critic_hint
                else (
                    "Result ready — call done, or critique_result only if needed."
                    if has_result
                    else (
                        "Prior explore failed — retry pandas_explore or done."
                        if has_error
                        else "No query_result yet — call pandas_explore. Do not call done."
                    )
                )
            )
        ),
    }
    try:
        decision: AgentDecision = structured.invoke(
            [
                SystemMessage(content=AGENT_SYSTEM),
                HumanMessage(content=json.dumps(payload, default=str)),
            ]
        )
        action: AgentAction = decision.action
    except Exception:  # noqa: BLE001
        if not has_result and not has_error:
            action = _force_explore_or_plan(has_plan=has_plan)
        else:
            action = "done"

    action = _normalize_agent_action(
        action,
        has_plan=has_plan,
        has_result=has_result,
        has_error=has_error,
        critic_hint=critic_hint,
        round_n=round_n,
    )

    return {**_append_silent(state), "agent_action": action}


def route_after_agent(state: CsvQAState) -> str:
    action = str(state.get("agent_action") or "done")
    if action == "plan_analysis":
        return "planner"
    if action == "pandas_explore":
        if needs_hitl_interrupt(state):
            return "approval_gate"
        return "csv_explorer"
    if action == "critique_result":
        return "critic"
    return "done"


def route_after_discovery_to_agent(state: CsvQAState) -> str:
    from app.agents.nodes import route_after_discovery

    decision = route_after_discovery(state)
    if decision == "synthesizer":
        return "synthesizer"
    return "agent"
