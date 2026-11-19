"""Request-scoped LLM provider/model override (safe across thread-pool workers)."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Any, Iterator

from app.core.config import Settings, get_settings

_llm_provider: ContextVar[str | None] = ContextVar("llm_provider", default=None)
_llm_model: ContextVar[str | None] = ContextVar("llm_model", default=None)

# Static allowlist — only options with configured API keys are returned to the UI.
_CATALOG: list[dict[str, str]] = [
    {
        "id": "google:gemini-3.5-flash-lite",
        "provider": "google",
        "model": "gemini-3.5-flash-lite",
        "label": "Gemini 3.5 Flash Lite",
    },
    {
        "id": "google:gemini-3.1-flash-lite",
        "provider": "google",
        "model": "gemini-3.1-flash-lite",
        "label": "Gemini 3.1 Flash Lite",
    },
    {
        "id": "google:gemini-2.5-flash",
        "provider": "google",
        "model": "gemini-2.5-flash",
        "label": "Gemini 2.5 Flash",
    },
    {
        "id": "groq:llama-3.3-70b-versatile",
        "provider": "groq",
        "model": "llama-3.3-70b-versatile",
        "label": "Groq Llama 3.3 70B",
    },
    {
        "id": "groq:llama-3.1-8b-instant",
        "provider": "groq",
        "model": "llama-3.1-8b-instant",
        "label": "Groq Llama 3.1 8B",
    },
    {
        "id": "openrouter:qwen/qwen4-max",
        "provider": "openrouter",
        "model": "qwen/qwen4-max",
        "label": "OpenRouter Qwen4 Max",
    },
    {
        "id": "openrouter:openai/gpt-4o-mini",
        "provider": "openrouter",
        "model": "openai/gpt-4o-mini",
        "label": "OpenRouter GPT-4o mini",
    },
]


def get_override() -> tuple[str | None, str | None]:
    return _llm_provider.get(), _llm_model.get()


def set_llm_override(
    provider: str | None, model: str | None
) -> tuple[Token, Token]:
    p = str(provider or "").strip() or None
    m = str(model or "").strip() or None
    return _llm_provider.set(p), _llm_model.set(m)


def reset_llm_override(tokens: tuple[Token, Token]) -> None:
    _llm_provider.reset(tokens[0])
    _llm_model.reset(tokens[1])


@contextmanager
def llm_override_scope(
    provider: str | None, model: str | None
) -> Iterator[None]:
    tokens = set_llm_override(provider, model)
    try:
        yield
    finally:
        reset_llm_override(tokens)


def _provider_configured(provider: str, settings: Settings) -> bool:
    key = provider.strip().lower()
    if key in {"google", "gemini"}:
        return bool(settings.google_api_key.strip())
    if key == "groq":
        return bool(settings.groq_api_key.strip())
    if key == "openrouter":
        return bool(settings.openrouter_api_key.strip())
    return False


def list_llm_options(settings: Settings | None = None) -> dict[str, Any]:
    """Options for the UI dropdown + server default."""
    settings = settings or get_settings()
    default_provider = (settings.default_llm_provider or "google").strip().lower()
    default_model = (settings.default_llm_model or "").strip()
    options: list[dict[str, str]] = []
    for item in _CATALOG:
        if not _provider_configured(item["provider"], settings):
            continue
        options.append(dict(item))

    # Ensure env default appears even if not in catalog.
    default_id = f"{default_provider}:{default_model}" if default_model else ""
    if (
        default_model
        and _provider_configured(default_provider, settings)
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
