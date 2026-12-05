from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ReportCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)


class ReportItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    question: str | None = Field(default=None, max_length=4000)
    chart: dict[str, Any]
    explorer_code: str | None = Field(default=None, max_length=100_000)
    conversation_id: UUID | None = None
    message_id: UUID | None = None


class ReportItemPatch(BaseModel):
    show_question: bool | None = None
    title: str | None = Field(default=None, min_length=1, max_length=255)


class ReportItemPublic(BaseModel):
    id: UUID
    report_id: UUID
    position: int
    title: str
    question: str | None = None
    show_question: bool = False
    chart: dict[str, Any]
    explorer_code: str | None = None
    conversation_id: UUID | None = None
    message_id: UUID | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportPublic(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    item_count: int = 0

    model_config = {"from_attributes": True}


class ReportDetail(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    items: list[ReportItemPublic] = Field(default_factory=list)

    model_config = {"from_attributes": True}
