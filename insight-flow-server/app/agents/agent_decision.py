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
- done: stop when you have a usable query_result, the analysis failed with an error, or no further tool helps.
Never call the same tool repeatedly without new critic feedback. Prefer done over busywork."""


class AgentDecision(BaseModel):
    action: AgentAction = Field(description="Next tool to run, or done")
    reason: str = Field(default="", description="Brief why this action")


def _append_silent(state: CsvQAState) -> dict[str, Any]:
    """Agent routing is internal — do not emit a user-facing step."""
    return {
        "agent_round": int(state.get("agent_round") or 0) + 1,
    }


def agent_node(state: CsvQAState) -> dict[str, Any]:
    round_n = int(state.get("agent_round") or 0)
    has_plan = bool(state.get("plan_steps"))
    has_result = bool(state.get("query_result"))
    has_error = bool(state.get("error")) and not has_result
    critic_hint = (state.get("critic_revision_hint") or "").strip()

    if round_n >= MAX_AGENT_ROUNDS:
        return {**_append_silent(state), "agent_action": "done"}
    if state.get("hitl_approved") is False:
        return {**_append_silent(state), "agent_action": "done"}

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
            "No plan yet — consider plan_analysis or go straight to pandas_explore "
            "for simple questions."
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
                        else "Continue with the next needed tool."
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
            action = "pandas_explore" if has_plan else "plan_analysis"
        else:
            action = "done"

    if action == "plan_analysis" and has_plan and not critic_hint:
        action = "pandas_explore" if not has_result else "done"
    if action == "critique_result" and not has_result:
        action = "pandas_explore" if not has_error else "done"
    if action == "pandas_explore" and has_result and not critic_hint:
        action = "done"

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
