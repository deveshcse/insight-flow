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
    chart_id: str | None = Field(default=None, max_length=255)
    document_id: UUID | None = None
    document_name: str | None = Field(default=None, max_length=512)
    data_source_id: UUID | None = None
    data_source_name: str | None = Field(default=None, max_length=255)
    answer_markdown: str | None = Field(default=None, max_length=50_000)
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
    chart_id: str | None = None
    document_id: UUID | None = None
    document_name: str | None = None
    data_source_id: UUID | None = None
    data_source_name: str | None = None
    answer_markdown: str | None = None
    explorer_code: str | None = None
    conversation_id: UUID | None = None
    message_id: UUID | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportChartRef(BaseModel):
    message_id: UUID
    chart_id: str


class ReportPublic(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    item_count: int = 0
    chart_refs: list[ReportChartRef] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ReportDetail(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    items: list[ReportItemPublic] = Field(default_factory=list)

    model_config = {"from_attributes": True}
