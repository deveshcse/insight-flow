"""Resolve API key + extras: request override → env fallback."""

from __future__ import annotations

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.llm.providers import normalize_provider
from app.llm.runtime import env_key_for_provider, get_credential_override


def resolve_api_credentials(
    provider: str,
    *,
    settings: Settings | None = None,
) -> tuple[str, dict[str, str]]:
    settings = settings or get_settings()
    key = normalize_provider(provider)
    override_key, extras = get_credential_override()
    if override_key:
        return override_key, extras
    env_key = env_key_for_provider(key, settings)
    if env_key:
        return env_key, extras
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=(
            f"No API key for provider '{key}'. "
            "Add one in Settings → LLM keys, or configure the server env key."
        ),
    )
