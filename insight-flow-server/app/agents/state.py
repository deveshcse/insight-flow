"""Shared LangGraph state for CSV Q&A."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentStep(TypedDict, total=False):
    agent: str
    status: str
    detail: str


class CsvQAState(TypedDict, total=False):
    question: str
    document_id: str
    filename: str
    profile: dict[str, Any]
    prep_profile: dict[str, Any]
    schema_columns: list[dict[str, str]]
    plan_steps: list[str]
    explorer_code: str
    query_result: dict[str, Any]
    answer: str
    charts: list[dict[str, Any]]
    next_question: dict[str, str] | None
    asked_questions: list[str]
    error: str
    steps: list[AgentStep]
