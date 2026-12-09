from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

FeedbackReason = Literal[
    "wrong_answer",
    "hallucination",
    "unclear",
    "chart_wrong",
    "other",
]


class AnswerFeedbackCreate(BaseModel):
    conversation_id: UUID
    message_id: UUID
    reason: FeedbackReason
    reason_text: str | None = Field(default=None, max_length=500)
    comment: str | None = Field(default=None, max_length=2000)
    question_snapshot: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def require_reason_text_when_other(self) -> "AnswerFeedbackCreate":
        detail = (self.reason_text or "").strip()
        if self.reason == "other" and not detail:
            raise ValueError("reason_text is required when reason is other")
        self.reason_text = detail or None
        if self.comment is not None:
            self.comment = self.comment.strip() or None
        if self.question_snapshot is not None:
            self.question_snapshot = self.question_snapshot.strip() or None
        return self


class AnswerFeedbackPublic(BaseModel):
    id: UUID
    conversation_id: UUID
    message_id: UUID
    reason: str
    reason_text: str | None = None
    comment: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminFeedbackRow(BaseModel):
    id: UUID
    user_id: UUID
    user_email: str
    user_name: str | None
    conversation_id: UUID
    message_id: UUID
    reason: str
    reason_text: str | None
    comment: str | None
    answer_snapshot: str
    question_snapshot: str | None
    created_at: datetime


class AdminFeedbackListResponse(BaseModel):
    items: list[AdminFeedbackRow]
