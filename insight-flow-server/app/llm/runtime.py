"""Request-scoped LLM provider/model/key override (safe across thread pools)."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Any, Iterator

from app.core.config import Settings, get_settings
from app.llm.catalog import LLM_MODEL_CATALOG
from app.llm.providers import normalize_provider

_llm_provider: ContextVar[str | None] = ContextVar("llm_provider", default=None)
_llm_model: ContextVar[str | None] = ContextVar("llm_model", default=None)
_llm_api_key: ContextVar[str | None] = ContextVar("llm_api_key", default=None)
_llm_extras: ContextVar[dict[str, str] | None] = ContextVar(
    "llm_extras", default=None
)
_llm_keys_by_provider: ContextVar[
    dict[str, tuple[str, dict[str, str]]] | None
] = ContextVar("llm_keys_by_provider", default=None)


def get_override() -> tuple[str | None, str | None]:
    return _llm_provider.get(), _llm_model.get()


def get_credential_override() -> tuple[str | None, dict[str, str]]:
    key = _llm_api_key.get()
    extras = _llm_extras.get() or {}
    return key, dict(extras)


def get_provider_credentials(
    provider: str,
) -> tuple[str, dict[str, str]] | None:
    bag = _llm_keys_by_provider.get() or {}
    return bag.get(normalize_provider(provider))


def set_llm_override(
    provider: str | None,
    model: str | None,
    *,
    api_key: str | None = None,
    extras: dict[str, str] | None = None,
    keys_by_provider: dict[str, tuple[str, dict[str, str]]] | None = None,
) -> tuple[Token, Token, Token, Token, Token]:
    p = str(provider or "").strip() or None
    m = str(model or "").strip() or None
    k = str(api_key or "").strip() or None
    e = dict(extras) if extras else None
    bag = dict(keys_by_provider) if keys_by_provider else None
    return (
        _llm_provider.set(p),
        _llm_model.set(m),
        _llm_api_key.set(k),
        _llm_extras.set(e),
        _llm_keys_by_provider.set(bag),
    )


def reset_llm_override(
    tokens: tuple[Token, Token, Token, Token, Token],
) -> None:
    _llm_provider.reset(tokens[0])
    _llm_model.reset(tokens[1])
    _llm_api_key.reset(tokens[2])
    _llm_extras.reset(tokens[3])
    _llm_keys_by_provider.reset(tokens[4])


@contextmanager
def llm_override_scope(
    provider: str | None,
    model: str | None,
    *,
    api_key: str | None = None,
    extras: dict[str, str] | None = None,
    keys_by_provider: dict[str, tuple[str, dict[str, str]]] | None = None,
) -> Iterator[None]:
    tokens = set_llm_override(
        provider,
        model,
        api_key=api_key,
        extras=extras,
        keys_by_provider=keys_by_provider,
    )
    try:
        yield
    finally:
        reset_llm_override(tokens)


def env_key_for_provider(provider: str, settings: Settings) -> str:
    key = normalize_provider(provider)
    mapping = {
        "google": settings.google_api_key,
        "openai": settings.openai_api_key,
        "anthropic": settings.anthropic_api_key,
        "groq": settings.groq_api_key,
        "openrouter": settings.openrouter_api_key,
        "mistral": settings.mistral_api_key,
    }
    return (mapping.get(key) or "").strip()


def provider_configured(
    provider: str,
    settings: Settings,
    *,
    user_providers: set[str] | None = None,
) -> bool:
    key = normalize_provider(provider)
    if user_providers and key in user_providers:
        return True
    if key == "azure":
        return False
    return bool(env_key_for_provider(key, settings))


def list_llm_options(
    settings: Settings | None = None,
    *,
    user_providers: set[str] | None = None,
) -> dict[str, Any]:
    """Options for the UI dropdown + server default."""
    settings = settings or get_settings()
    default_provider = normalize_provider(
        settings.default_llm_provider or "google"
    )
    default_model = (settings.default_llm_model or "").strip()
    options: list[dict[str, str]] = []
    for item in LLM_MODEL_CATALOG:
        if not provider_configured(
            item["provider"], settings, user_providers=user_providers
        ):
            continue
        options.append(dict(item))

    default_id = f"{default_provider}:{default_model}" if default_model else ""
    if (
        default_model
        and provider_configured(
            default_provider, settings, user_providers=user_providers
        )
        and not any(o["id"] == default_id for o in options)
    ):
        options.insert(
            0,
            {
                "id": default_id,
                "provider": default_provider,
                "model": default_model,
                "label": f"{default_provider} / {default_model}",
            },
        )

    default = next((o for o in options if o["id"] == default_id), None)
    if default is None and options:
        default = options[0]
    return {
        "default_id": (default or {}).get("id"),
        "default_provider": (default or {}).get("provider") or default_provider,
        "default_model": (default or {}).get("model") or default_model,
        "options": options,
    }
