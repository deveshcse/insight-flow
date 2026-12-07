from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    accept_terms: bool = False


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20)
    password: str = Field(min_length=8, max_length=128)


class UserPublic(BaseModel):
    id: UUID
    email: EmailStr
    name: str | None
    is_admin: bool = False
    product_tour_completed: bool = False
    terms_accepted_version: str | None = None
    terms_accepted_at: datetime | None = None
    terms_current_version: str
    needs_terms_acceptance: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserPreferencesUpdate(BaseModel):
    """Partial preference updates from the dashboard / tour / terms gate."""

    product_tour_completed: bool | None = None
    terms_action: Literal["accept", "reject"] | None = None


class AuthResponse(BaseModel):
    """Access token is returned in the body; refresh token is HTTP-only cookie."""

    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class TokenPairResponse(BaseModel):
    """Internal service result before cookie attachment."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserPublic


class MessageResponse(BaseModel):
    message: str
