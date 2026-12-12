from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DataSourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    host: str = Field(min_length=1, max_length=512)
    port: int = Field(default=5432, ge=1, le=65535)
    database_name: str = Field(min_length=1, max_length=255)
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)
    ssl_mode: str = Field(default="prefer", max_length=32)
    engine: Literal["postgres"] = "postgres"


class DataSourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    host: str | None = Field(default=None, min_length=1, max_length=512)
    port: int | None = Field(default=None, ge=1, le=65535)
    database_name: str | None = Field(default=None, min_length=1, max_length=255)
    username: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = Field(default=None, min_length=1, max_length=1024)
    ssl_mode: str | None = Field(default=None, max_length=32)


class DataSourcePublic(BaseModel):
    id: UUID
    name: str
    engine: str
    host: str
    port: int
    database_name: str
    username: str
    ssl_mode: str
    last_tested_at: datetime | None = None
    last_test_ok: bool | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DataSourceConnectionProbe(BaseModel):
    """Unsaved credentials used only to probe connectivity before create."""

    host: str = Field(min_length=1, max_length=512)
    port: int = Field(default=5432, ge=1, le=65535)
    database_name: str = Field(min_length=1, max_length=255)
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)
    ssl_mode: str = Field(default="prefer", max_length=32)
    engine: Literal["postgres"] = "postgres"


class DataSourceTestResult(BaseModel):
    ok: bool
    server_version: str | None = None
    detail: str | None = None


class SchemaColumn(BaseModel):
    name: str
    data_type: str
    nullable: bool = True
    null_fraction: float | None = None
    distinct_count: int | None = None
    min_value: str | None = None
    max_value: str | None = None
    sample_values: list[str] = Field(default_factory=list)


class SchemaTable(BaseModel):
    name: str
    columns: list[SchemaColumn] = Field(default_factory=list)
    row_count: int | None = None
    profiled: bool = False
    profile_error: str | None = None


class DataSourceSchemaResponse(BaseModel):
    tables: list[SchemaTable] = Field(default_factory=list)
    cached: bool = False


class ScheduleQuestionIn(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class ReportScheduleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    frequency: Literal["daily", "weekly", "monthly"]
    time_utc: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    weekday: int | None = Field(default=None, ge=0, le=6)
    day_of_month: int | None = Field(default=None, ge=1, le=28)
    enabled: bool = True
    questions: list[ScheduleQuestionIn] = Field(min_length=1, max_length=20)


class ReportScheduleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    frequency: Literal["daily", "weekly", "monthly"] | None = None
    time_utc: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    weekday: int | None = Field(default=None, ge=0, le=6)
    day_of_month: int | None = Field(default=None, ge=1, le=28)
    enabled: bool | None = None
    questions: list[ScheduleQuestionIn] | None = Field(
        default=None, min_length=1, max_length=20
    )


class ScheduleQuestionPublic(BaseModel):
    id: UUID
    position: int
    question: str

    model_config = {"from_attributes": True}


class ReportScheduleRunPublic(BaseModel):
    id: UUID
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    report_id: UUID | None = None
    error: str | None = None

    model_config = {"from_attributes": True}


class ReportSchedulePublic(BaseModel):
    id: UUID
    data_source_id: UUID
    name: str
    frequency: str
    time_utc: str
    weekday: int | None = None
    day_of_month: int | None = None
    enabled: bool
    next_run_at: datetime | None = None
    last_run_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    questions: list[ScheduleQuestionPublic] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class SuggestQuestionsResponse(BaseModel):
    questions: list[str] = Field(default_factory=list)
