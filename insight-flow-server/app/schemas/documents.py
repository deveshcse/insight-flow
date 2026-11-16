from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentPublic(BaseModel):
    id: UUID
    filename: str
    file_type: str | None
    size_bytes: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentDownloadResponse(BaseModel):
    document_id: UUID
    filename: str
    download_url: str
    expires_in_seconds: int = Field(default=60)
