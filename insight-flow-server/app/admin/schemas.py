from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr


class AdminUserRow(BaseModel):
    id: UUID
    email: EmailStr
    name: str | None
    is_active: bool
    is_admin: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminUserListResponse(BaseModel):
    users: list[AdminUserRow]
