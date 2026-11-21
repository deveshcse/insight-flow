"""Supported LLM provider ids and credential field rules."""

from __future__ import annotations

SUPPORTED_LLM_PROVIDERS: tuple[str, ...] = (
    "google",
    "openai",
    "anthropic",
    "groq",
    "openrouter",
    "mistral",
    "azure",
)

PROVIDER_LABELS: dict[str, str] = {
    "google": "Google Gemini",
    "openai": "OpenAI",
    "anthropic": "Anthropic",
    "groq": "Groq",
    "openrouter": "OpenRouter",
    "mistral": "Mistral",
    "azure": "Azure OpenAI",
}

# Non-secret extras accepted per provider (stored encrypted alongside the key).
PROVIDER_EXTRA_FIELDS: dict[str, tuple[str, ...]] = {
    "google": (),
    "openai": ("organization_id", "project_id"),
    "anthropic": ("workspace_id",),
    "groq": (),
    "openrouter": (),
    "mistral": (),
    "azure": ("base_url",),
}


def normalize_provider(provider: str) -> str:
    key = (provider or "").strip().lower()
    if key in {"gemini"}:
        return "google"
    return key


def is_supported_provider(provider: str) -> bool:
    return normalize_provider(provider) in SUPPORTED_LLM_PROVIDERS
