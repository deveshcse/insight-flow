"""CRUD for per-user encrypted LLM API keys."""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_read_cache import (
    NS_LLM_CREDENTIALS,
    NS_LLM_PROVIDERS,
    get_json,
    invalidate_llm_credentials,
    set_json,
)
from app.core.config import get_settings
from app.core.credential_crypto import (
    decrypt_secret,
    encrypt_secret,
    key_last4,
)
from app.llm.catalog import LLM_MODEL_CATALOG
from app.llm.providers import (
    PROVIDER_EXTRA_FIELDS,
    PROVIDER_LABELS,
    SUPPORTED_LLM_PROVIDERS,
    is_supported_provider,
    normalize_provider,
)
from app.llm.runtime import env_key_for_provider
from app.models.llm_credential import UserLlmCredential
from app.models.user import User
from app.repositories import llm_credentials as cred_repo
from app.schemas.llm_credentials import (
    LlmCredentialPublic,
    LlmCredentialsListResponse,
    LlmCredentialUpsertRequest,
)


def _require_provider(provider: str) -> str:
    key = normalize_provider(provider)
    if not is_supported_provider(key):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported LLM provider: {provider}",
        )
    return key


def _extras_from_payload(
    provider: str, payload: Any, *, require_azure_base_url: bool = True
) -> dict[str, str]:
    allowed = PROVIDER_EXTRA_FIELDS.get(provider, ())
    extras: dict[str, str] = {}
    for field in allowed:
        value = getattr(payload, field, None)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            extras[field] = text
    if (
        require_azure_base_url
        and provider == "azure"
        and "base_url" not in extras
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Azure OpenAI requires base_url (resource endpoint)",
        )
    return extras


def _decrypt_extras(row: UserLlmCredential) -> dict[str, str]:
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


def _catalog_labels(provider: str) -> list[str]:
    return [
        item["label"]
        for item in LLM_MODEL_CATALOG
        if item["provider"] == provider
    ]


def _public_row(
    provider: str, row: UserLlmCredential | None
) -> LlmCredentialPublic:
    extras = _decrypt_extras(row) if row else {}
    optional = [
        f for f in PROVIDER_EXTRA_FIELDS.get(provider, ()) if f != "base_url"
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
        default_models=_catalog_labels(provider) if server_configured else [],
    )


async def list_credentials(
    session: AsyncSession, *, user: User
) -> LlmCredentialsListResponse:
    cached = get_json(NS_LLM_CREDENTIALS, user.id)
    if cached is not None:
        return LlmCredentialsListResponse.model_validate(cached)
    rows = await cred_repo.list_for_user(session, user_id=user.id)
    by_provider = {r.provider: r for r in rows}
    providers = [
        _public_row(provider, by_provider.get(provider))
        for provider in SUPPORTED_LLM_PROVIDERS
    ]
    response = LlmCredentialsListResponse(providers=providers)
    set_json(NS_LLM_CREDENTIALS, user.id, response.model_dump(mode="json"))
    return response


async def upsert_credential(
    session: AsyncSession,
    *,
    user: User,
    provider: str,
    payload: LlmCredentialUpsertRequest,
) -> LlmCredentialPublic:
    key = _require_provider(provider)
    extras = _extras_from_payload(key, payload, require_azure_base_url=False)
    existing = await cred_repo.get_for_user_provider(
        session, user_id=user.id, provider=key
    )
    if key == "azure" and "base_url" not in extras:
        prior = _decrypt_extras(existing) if existing else {}
        if prior.get("base_url"):
            extras = {**prior, **extras}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Azure OpenAI requires base_url (resource endpoint)",
            )
    api_key_ciphertext = encrypt_secret(payload.api_key)
    extras_ciphertext = (
        encrypt_secret(json.dumps(extras, separators=(",", ":")))
        if extras
        else None
    )
    row = await cred_repo.upsert(
        session,
        user_id=user.id,
        provider=key,
        api_key_ciphertext=api_key_ciphertext,
        extras_ciphertext=extras_ciphertext,
        key_last4=key_last4(payload.api_key),
    )
    await session.commit()
    invalidate_llm_credentials(user.id)
    return _public_row(key, row)


async def delete_credential(
    session: AsyncSession, *, user: User, provider: str
) -> None:
    key = _require_provider(provider)
    deleted = await cred_repo.delete_for_user_provider(
        session, user_id=user.id, provider=key
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No credential stored for this provider",
        )
    await session.commit()
    invalidate_llm_credentials(user.id)


async def load_decrypted_credential(
    session: AsyncSession, *, user_id: UUID, provider: str
) -> tuple[str, dict[str, str]] | None:
    """Return (api_key, extras) for a user provider, or None."""
    key = normalize_provider(provider)
    row = await cred_repo.get_for_user_provider(
        session, user_id=user_id, provider=key
    )
    if row is None:
        return None
    return decrypt_secret(row.api_key_ciphertext), _decrypt_extras(row)


async def providers_configured_for_user(
    session: AsyncSession, *, user_id: UUID
) -> set[str]:
    cached = get_json(NS_LLM_PROVIDERS, user_id)
    if isinstance(cached, list):
        return set(str(provider) for provider in cached)
    rows = await cred_repo.list_for_user(session, user_id=user_id)
    providers = {r.provider for r in rows}
    set_json(NS_LLM_PROVIDERS, user_id, sorted(providers))
    return providers
