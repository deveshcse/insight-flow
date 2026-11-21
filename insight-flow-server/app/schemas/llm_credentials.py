from __future__ import annotations

from pydantic import BaseModel, Field


class LlmCredentialUpsertRequest(BaseModel):
    api_key: str = Field(min_length=1, max_length=4096)
    base_url: str | None = Field(default=None, max_length=512)
    organization_id: str | None = Field(default=None, max_length=128)
    project_id: str | None = Field(default=None, max_length=128)
    workspace_id: str | None = Field(default=None, max_length=128)


class LlmCredentialValidateRequest(BaseModel):
    api_key: str | None = Field(default=None, max_length=4096)
    base_url: str | None = Field(default=None, max_length=512)
    organization_id: str | None = Field(default=None, max_length=128)
    project_id: str | None = Field(default=None, max_length=128)
    workspace_id: str | None = Field(default=None, max_length=128)


class LlmCredentialPublic(BaseModel):
    provider: str
    label: str
    configured: bool = False
    server_configured: bool = False
    key_last4: str | None = None
    has_base_url: bool = False
    has_organization_id: bool = False
    has_project_id: bool = False
    has_workspace_id: bool = False
    requires_base_url: bool = False
    optional_fields: list[str] = Field(default_factory=list)
    default_models: list[str] = Field(default_factory=list)


class LlmCredentialsListResponse(BaseModel):
    providers: list[LlmCredentialPublic]


class LlmCredentialValidateResponse(BaseModel):
    ok: bool
    detail: str = ""
