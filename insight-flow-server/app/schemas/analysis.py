from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    document_id: UUID
    conversation_id: UUID | None = None


class SuggestedQuestionPublic(BaseModel):
    label: str
    question: str


class SuggestionsRequest(BaseModel):
    document_id: UUID


class SuggestionsResponse(BaseModel):
    document_id: UUID
    suggestions: list[SuggestedQuestionPublic] = Field(default_factory=list)


class AgentStepPublic(BaseModel):
    agent: str
    status: str
    detail: str = ""


class AskResponse(BaseModel):
    conversation_id: UUID
    thread_id: str
    document_id: UUID
    question: str
    answer: str
    plan_steps: list[str] = Field(default_factory=list)
    explorer_code: str | None = None
    query_result: dict[str, Any] | None = None
    charts: list[dict[str, Any]] = Field(default_factory=list)
    steps: list[AgentStepPublic] = Field(default_factory=list)
    error: str | None = None


class ConversationPublic(BaseModel):
    id: UUID
    document_id: UUID | None
    title: str | None
    thread_id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationMessagePublic(BaseModel):
    id: UUID
    role: str
    content: str
    meta: dict[str, Any] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetail(ConversationPublic):
    messages: list[ConversationMessagePublic] = Field(default_factory=list)
