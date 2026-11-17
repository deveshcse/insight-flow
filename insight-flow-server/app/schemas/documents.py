from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ColumnProfile(BaseModel):
    """Legacy lightweight column stats (kept for document-level profile JSON)."""

    name: str
    dtype: str
    null_count: int = 0
    null_pct: float = 0.0
    unique_count: int = 0
    sample_values: list[Any] = Field(default_factory=list)


class DocumentProfile(BaseModel):
    format: str = "csv"
    row_count: int
    column_count: int
    duplicate_row_count: int = 0
    notes: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    long_format: dict[str, Any] | None = None
    columns: list[ColumnProfile] = Field(default_factory=list)
    sample_rows: list[dict[str, Any]] = Field(default_factory=list)
    profile_text: str | None = None
    # Cached STEP 0 LLM full-file verdict (set during prepare-columns).
    file_profile: dict[str, Any] | None = None


class DocumentColumnPublic(BaseModel):
    id: UUID | None = None
    position: int
    original_name: str
    display_name: str
    description: str | None = None
    dtype: str | None = None
    role: str | None = None
    null_count: int = 0
    unique_count: int = 0
    sample_values: list[Any] = Field(default_factory=list)
    is_ignored: bool = False
    ignore_reason: str | None = None

    model_config = {"from_attributes": True}


class DocumentColumnDraft(BaseModel):
    """Column draft returned by prepare-columns (not yet persisted)."""

    position: int
    original_name: str
    display_name: str
    description: str | None = None
    dtype: str | None = None
    role: str | None = None
    null_count: int = 0
    unique_count: int = 0
    sample_values: list[Any] = Field(default_factory=list)
    is_ignored: bool = False
    ignore_reason: str | None = None


class PrepareColumnsResponse(BaseModel):
    document_id: UUID
    filename: str
    profile: DocumentProfile
    columns: list[DocumentColumnDraft]


class DocumentColumnSaveItem(BaseModel):
    position: int
    original_name: str
    display_name: str
    description: str | None = None
    dtype: str | None = None
    role: str | None = None
    null_count: int = 0
    unique_count: int = 0
    sample_values: list[Any] = Field(default_factory=list)
    is_ignored: bool = False
    ignore_reason: str | None = None


class SaveColumnsRequest(BaseModel):
    columns: list[DocumentColumnSaveItem] = Field(min_length=1)
    profile: DocumentProfile | None = None


class DocumentPublic(BaseModel):
    id: UUID
    filename: str
    file_type: str | None
    size_bytes: int | None
    profile: DocumentProfile | None = None
    profiled_at: datetime | None = None
    columns_configured_at: datetime | None = None
    columns: list[DocumentColumnPublic] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentDownloadResponse(BaseModel):
    document_id: UUID
    filename: str
    download_url: str
    expires_in_seconds: int = Field(default=60)


class DocumentRowPublic(BaseModel):
    row_index: int
    status: Literal["keep", "ignore"]
    values: dict[str, Any] = Field(default_factory=dict)


class DocumentRowsResponse(BaseModel):
    document_id: UUID
    filename: str
    columns: list[str]
    total_rows: int
    offset: int
    limit: int
    kept: int
    ignored: int
    # all | keep | ignore — total_rows is the filtered match count when not all.
    status_filter: Literal["all", "keep", "ignore"] = "all"
    file_row_count: int | None = None
    analysis_status: str | None = None
    data_handling: str | None = None
    rows: list[DocumentRowPublic] = Field(default_factory=list)


class SaveFileProfileRequest(BaseModel):
    """Persist user-edited keep/ignore ranges from the data review table."""

    usable_row_ranges: list[dict[str, int]] = Field(default_factory=list)
    ignored_row_ranges: list[dict[str, int]] = Field(default_factory=list)
    analysis_status: Literal["ready", "partial", "blocked"] | None = None
    data_handling: str | None = None
    needs_user_confirm: bool | None = None
