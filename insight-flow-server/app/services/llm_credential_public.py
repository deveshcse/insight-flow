"""Build public credential rows (never includes plaintext keys)."""

from __future__ import annotations

import json

from fastapi import HTTPException

from app.core.config import get_settings
from app.core.credential_crypto import decrypt_secret
from app.llm.catalog import LLM_MODEL_CATALOG
from app.llm.providers import PROVIDER_EXTRA_FIELDS, PROVIDER_LABELS
from app.llm.runtime import env_key_for_provider
from app.models.llm_credential import UserLlmCredential
from app.schemas.llm_credentials import LlmCredentialPublic


def decrypt_extras(row: UserLlmCredential) -> dict[str, str]:
    if not row.extras_ciphertext:
        return {}
    try:
        raw = decrypt_secret(row.extras_ciphertext)
    except HTTPException:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items() if str(v).strip()}


def catalog_labels(provider: str) -> list[str]:
    return [
        item["label"]
        for item in LLM_MODEL_CATALOG
        if item["provider"] == provider
    ]


def public_row(
    provider: str, row: UserLlmCredential | None
) -> LlmCredentialPublic:
    extras = decrypt_extras(row) if row else {}
    optional = [
        field
        for field in PROVIDER_EXTRA_FIELDS.get(provider, ())
        if field != "base_url"
    ]
    server_configured = bool(env_key_for_provider(provider, get_settings()))
    return LlmCredentialPublic(
        provider=provider,
        label=PROVIDER_LABELS.get(provider, provider),
        configured=row is not None,
        server_configured=server_configured,
        key_last4=row.key_last4 if row else None,
        has_base_url=bool(extras.get("base_url")),
        has_organization_id=bool(extras.get("organization_id")),
        has_project_id=bool(extras.get("project_id")),
        has_workspace_id=bool(extras.get("workspace_id")),
        requires_base_url=provider == "azure",
        optional_fields=optional,
        default_models=catalog_labels(provider) if server_configured else [],
    )
