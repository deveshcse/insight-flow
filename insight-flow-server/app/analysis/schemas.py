from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    document_id: UUID | None = None
    document_ids: list[UUID] = Field(default_factory=list)
    conversation_id: UUID | None = None

    @model_validator(mode="after")
    def _normalize_document_ids(self) -> "AskRequest":
        ids = list(self.document_ids or [])
        if self.document_id is not None and self.document_id not in ids:
            ids.insert(0, self.document_id)
        if not ids:
            raise ValueError("document_ids or document_id is required")
        # Dedupe preserving order
        seen: set[UUID] = set()
        ordered: list[UUID] = []
        for item in ids:
            if item in seen:
                continue
            seen.add(item)
            ordered.append(item)
        self.document_ids = ordered
        self.document_id = ordered[0]
        return self


class SuggestedQuestionPublic(BaseModel):
    label: str
    question: str


class SuggestionsRequest(BaseModel):
    document_id: UUID


class SuggestionsResponse(BaseModel):
    document_id: UUID
    suggestions: list[SuggestedQuestionPublic] = Field(default_factory=list)


class LlmOptionPublic(BaseModel):
    id: str
    provider: str
    model: str
    label: str


class LlmOptionsResponse(BaseModel):
    default_id: str | None = None
    default_provider: str
    default_model: str
    options: list[LlmOptionPublic] = Field(default_factory=list)


class AgentStepPublic(BaseModel):
    agent: str
    status: str
    detail: str = ""


class AskResponse(BaseModel):
    conversation_id: UUID
    thread_id: str
    document_id: UUID
    document_ids: list[UUID] = Field(default_factory=list)
    question: str
    answer: str
    plan_steps: list[str] = Field(default_factory=list)
    explorer_code: str | None = None
    query_result: dict[str, Any] | None = None
    charts: list[dict[str, Any]] = Field(default_factory=list)
    steps: list[AgentStepPublic] = Field(default_factory=list)
    used_documents: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None


class ConversationDocumentPublic(BaseModel):
    """Slim attachment row for conversation detail / list."""

    id: UUID
    filename: str
    file_type: str | None = None
    columns_configured_at: datetime | None = None
    rag_status: str | None = None

    model_config = {"from_attributes": True}


class ConversationPublic(BaseModel):
    id: UUID
    document_id: UUID | None
    title: str | None
    thread_id: str
    created_at: datetime
    updated_at: datetime
    documents: list[ConversationDocumentPublic] = Field(default_factory=list)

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
