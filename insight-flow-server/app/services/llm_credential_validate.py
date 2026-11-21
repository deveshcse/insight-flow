"""Validate a provider API key with a cheap ping."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.llm_credentials import (
    LlmCredentialValidateRequest,
    LlmCredentialValidateResponse,
)
from app.services.llm_credential_service import (
    _extras_from_payload,
    _require_provider,
    load_decrypted_credential,
)


def _validate_with_key(
    provider: str, api_key: str, extras: dict[str, str]
) -> LlmCredentialValidateResponse:
    from app.llm.provider import ping_provider

    try:
        ping_provider(provider, api_key=api_key, extras=extras)
        return LlmCredentialValidateResponse(ok=True, detail="Key accepted")
    except HTTPException as exc:
        detail = str(exc.detail) if exc.detail else "Validation failed"
        return LlmCredentialValidateResponse(ok=False, detail=detail)
    except Exception as exc:  # noqa: BLE001 — surface provider errors to UI
        return LlmCredentialValidateResponse(ok=False, detail=str(exc)[:300])


async def validate_credential(
    session: AsyncSession,
    *,
    user: User,
    provider: str,
    payload: LlmCredentialValidateRequest,
) -> LlmCredentialValidateResponse:
    key = _require_provider(provider)
    api_key = (payload.api_key or "").strip()
    extras = _extras_from_payload(
        key, payload, require_azure_base_url=False
    )
    if not api_key:
        stored = await load_decrypted_credential(
            session, user_id=user.id, provider=key
        )
        if stored is None:
            raise HTTPException(
                status_code=400,
                detail="Provide an API key or save one first",
            )
        api_key, extras = stored
    elif key == "azure" and "base_url" not in extras:
        stored = await load_decrypted_credential(
            session, user_id=user.id, provider=key
        )
        if stored and stored[1].get("base_url"):
            extras = {**stored[1], **extras}
        else:
            raise HTTPException(
                status_code=400,
                detail="Azure OpenAI requires base_url (resource endpoint)",
            )
    return _validate_with_key(key, api_key, extras)
