"""Resolve API key + extras: per-provider BYOK bag → primary override → env."""

from __future__ import annotations

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.llm.providers import normalize_provider
from app.llm.runtime import (
    env_key_for_provider,
    get_credential_override,
    get_override,
    get_provider_credentials,
)


def resolve_api_credentials(
    provider: str,
    *,
    settings: Settings | None = None,
) -> tuple[str, dict[str, str]]:
    settings = settings or get_settings()
    key = normalize_provider(provider)

    bag_hit = get_provider_credentials(key)
    if bag_hit is not None:
        return bag_hit[0], dict(bag_hit[1])

    override_provider, _override_model = get_override()
    override_key, extras = get_credential_override()
    scoped_provider = normalize_provider(
        override_provider or settings.default_llm_provider or "google"
    )
    if override_key and scoped_provider == key:
        return override_key, extras

    env_key = env_key_for_provider(key, settings)
    if env_key:
        return env_key, {}
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=(
            f"No API key for provider '{key}'. "
            "Add one in Settings → LLM keys, or configure the server env key."
        ),
    )
