"""Shared LangGraph state for CSV Q&A."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentStep(TypedDict, total=False):
    agent: str
    status: str
    detail: str


class FrameMeta(TypedDict, total=False):
    document_id: str
    filename: str
    alias: str
    profile: dict[str, Any]
    prep_profile: dict[str, Any]
    schema_columns: list[dict[str, str]]


class CsvQAState(TypedDict, total=False):
    question: str
    document_id: str
    filename: str
    profile: dict[str, Any]
    prep_profile: dict[str, Any]
    schema_columns: list[dict[str, str]]
    frames: list[FrameMeta]
    # STEP 0 LLM file-profile gate (ready | partial | blocked)
    analysis_status: str
    data_handling: str
    plan_steps: list[str]
    explorer_code: str
    filters_used: list[str]
    query_result: dict[str, Any]
    # Critic / verifier
    critic_ok: bool
    critic_issues: list[str]
    critic_notes: str
    critic_revision_hint: str | None
    critic_pass: int
    # HITL approval gate (before expensive explorer work)
    auto_approve_hitl: bool
    hitl_required: bool
    hitl_approved: bool | None
    hitl_request: dict[str, Any] | None
    # Tool-loop orchestration (LLM chooses next tool)
    agent_action: str
    agent_round: int
    answer: str
    charts: list[dict[str, Any]]
    next_question: dict[str, str] | None
    asked_questions: list[str]
    used_documents: list[dict[str, Any]]
    error: str
    steps: list[AgentStep]
