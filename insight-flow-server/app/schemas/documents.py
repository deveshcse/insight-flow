from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ColumnProfile(BaseModel):
    name: str
    dtype: str
    null_count: int
    null_pct: float
    unique_count: int
    sample_values: list[Any] = Field(default_factory=list)


class DocumentProfile(BaseModel):
    format: str
    row_count: int
    column_count: int
    duplicate_row_count: int = 0
    columns: list[ColumnProfile] = Field(default_factory=list)
    sample_rows: list[dict[str, Any]] = Field(default_factory=list)


class DocumentPublic(BaseModel):
    id: UUID
    filename: str
    file_type: str | None
    size_bytes: int | None
    profile: DocumentProfile | None = None
    profiled_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentDownloadResponse(BaseModel):
    document_id: UUID
    filename: str
    download_url: str
    expires_in_seconds: int = Field(default=60)
