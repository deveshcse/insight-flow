"""Static LLM model catalog for the chat dropdown."""

from __future__ import annotations

LLM_MODEL_CATALOG: list[dict[str, str]] = [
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
        "id": "openai:gpt-4o-mini",
        "provider": "openai",
        "model": "gpt-4o-mini",
        "label": "OpenAI GPT-4o mini",
    },
    {
        "id": "openai:gpt-4.1-mini",
        "provider": "openai",
        "model": "gpt-4.1-mini",
        "label": "OpenAI GPT-4.1 mini",
    },
    {
        "id": "anthropic:claude-sonnet-4-5",
        "provider": "anthropic",
        "model": "claude-sonnet-4-5",
        "label": "Anthropic Claude Sonnet 4.5",
    },
    {
        "id": "anthropic:claude-haiku-4-5",
        "provider": "anthropic",
        "model": "claude-haiku-4-5",
        "label": "Anthropic Claude Haiku 4.5",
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
    {
        "id": "mistral:mistral-small-latest",
        "provider": "mistral",
        "model": "mistral-small-latest",
        "label": "Mistral Small",
    },
    {
        "id": "azure:deployment",
        "provider": "azure",
        "model": "deployment",
        "label": "Azure OpenAI (deployment name)",
    },
]
