"""Classify whether the active key is server env or user BYOK."""

from __future__ import annotations

from app.core.config import get_settings
from app.llm.providers import normalize_provider
from app.llm.runtime import (
    get_credential_override,
    get_override,
    get_provider_credentials,
)


def resolve_key_source(provider: str) -> str:
    key = normalize_provider(provider)
    if get_provider_credentials(key) is not None:
        return "byok"
    override_key, _extras = get_credential_override()
    override_provider, _model = get_override()
    settings = get_settings()
    scoped = normalize_provider(
        override_provider or settings.default_llm_provider or "google"
    )
    if override_key and scoped == key:
        return "byok"
    return "server"
