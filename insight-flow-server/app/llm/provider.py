"""Model provider factory (Gemini / OpenAI / Anthropic / Groq / …)."""

from __future__ import annotations

from fastapi import HTTPException, status
from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import Settings, get_settings
from app.llm.providers import normalize_provider
from app.llm.resolve_key import resolve_api_credentials
from app.llm.runtime import get_override
from app.usage.key_source import resolve_key_source
from app.usage.meter_chat import wrap_chat_model


def get_chat_model(
    *,
    settings: Settings | None = None,
    provider: str | None = None,
    model: str | None = None,
    temperature: float = 0.1,
) -> BaseChatModel:
    settings = settings or get_settings()
    override_provider, override_model = get_override()
    chosen = normalize_provider(
        provider
        or override_provider
        or settings.default_llm_provider
        or "google"
    )
    model_name = (
        model or override_model or settings.default_llm_model or ""
    ).strip()
    api_key, extras = resolve_api_credentials(chosen, settings=settings)
    llm = _build_chat_model(
        chosen,
        model_name=model_name,
        api_key=api_key,
        extras=extras,
        temperature=temperature,
    )
    return wrap_chat_model(
        llm,
        provider=chosen,
        model_name=model_name or _default_model_name(chosen),
        key_source=resolve_key_source(chosen),
    )


def _default_model_name(provider: str) -> str:
    return {
        "google": "gemini-3.1-flash-lite",
        "openai": "gpt-4o-mini",
        "anthropic": "claude-sonnet-4-5",
        "groq": "llama-3.3-70b-versatile",
        "openrouter": "qwen/qwen4-max",
        "mistral": "mistral-small-latest",
        "azure": "deployment",
    }.get(provider, "unknown")


def _build_chat_model(
    chosen: str,
    *,
    model_name: str,
    api_key: str,
    extras: dict[str, str],
    temperature: float,
) -> BaseChatModel:
    if chosen == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model_name or "gemini-3.1-flash-lite",
            google_api_key=api_key,
            temperature=temperature,
        )

    if chosen == "openai":
        from langchain_openai import ChatOpenAI

        kwargs: dict = {
            "model": model_name or "gpt-4o-mini",
            "api_key": api_key,
            "temperature": temperature,
        }
        if extras.get("organization_id"):
            kwargs["organization"] = extras["organization_id"]
        if extras.get("project_id"):
            kwargs["project"] = extras["project_id"]
        return ChatOpenAI(**kwargs)

    if chosen == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=model_name or "claude-sonnet-4-5",
            api_key=api_key,
            temperature=temperature,
        )

    if chosen == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=model_name or "llama-3.3-70b-versatile",
            api_key=api_key,
            temperature=temperature,
        )

    if chosen == "openrouter":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=model_name or "qwen/qwen4-max",
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            temperature=temperature,
            max_tokens=8192,
            extra_body={"reasoning": {"enabled": True}},
            default_headers={
                "HTTP-Referer": "https://insightflow.local",
                "X-Title": "InsightFlow AI",
            },
        )

    if chosen == "mistral":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=model_name or "mistral-small-latest",
            api_key=api_key,
            base_url="https://api.mistral.ai/v1",
            temperature=temperature,
        )

    if chosen == "azure":
        from langchain_openai import AzureChatOpenAI

        base_url = (extras.get("base_url") or "").strip()
        if not base_url:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Azure OpenAI requires base_url in Settings",
            )
        return AzureChatOpenAI(
            azure_endpoint=base_url.rstrip("/"),
            api_key=api_key,
            azure_deployment=model_name or "deployment",
            api_version="2024-12-01-preview",
            temperature=temperature,
        )

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported LLM provider: {chosen}",
    )


def ping_provider(
    provider: str,
    *,
    api_key: str,
    extras: dict[str, str] | None = None,
) -> None:
    """Cheap connectivity check; raises HTTPException on failure."""
    from app.llm.runtime import llm_override_scope

    key = normalize_provider(provider)
    defaults = {
        "google": "gemini-2.5-flash",
        "openai": "gpt-4o-mini",
        "anthropic": "claude-haiku-4-5",
        "groq": "llama-3.1-8b-instant",
        "openrouter": "openai/gpt-4o-mini",
        "mistral": "mistral-small-latest",
        "azure": "deployment",
    }
    model = defaults.get(key, "gpt-4o-mini")
    with llm_override_scope(
        key, model, api_key=api_key, extras=extras or {}
    ):
        llm = get_chat_model(temperature=0)
        # Tiny invoke — many providers reject empty; use one token.
        llm.invoke("ping")
