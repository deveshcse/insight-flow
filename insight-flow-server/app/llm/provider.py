"""Model provider abstraction (Gemini / Groq / OpenRouter-ready)."""

from __future__ import annotations

from fastapi import HTTPException, status
from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import Settings, get_settings


def get_chat_model(
    *,
    settings: Settings | None = None,
    provider: str | None = None,
    model: str | None = None,
    temperature: float = 0.1,
) -> BaseChatModel:
    from app.llm.runtime import get_override

    settings = settings or get_settings()
    override_provider, override_model = get_override()
    chosen = (
        provider
        or override_provider
        or settings.default_llm_provider
        or "google"
    ).strip().lower()
    model_name = (
        model or override_model or settings.default_llm_model or ""
    ).strip()

    if chosen in {"google", "gemini"}:
        if not settings.google_api_key.strip():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GOOGLE_API_KEY is not configured",
            )
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model_name or "gemini-3.1-flash-lite",
            google_api_key=settings.google_api_key,
            temperature=temperature,
        )

    if chosen == "groq":
        if not settings.groq_api_key.strip():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GROQ_API_KEY is not configured",
            )
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=model_name or "llama-3.3-70b-versatile",
            api_key=settings.groq_api_key,
            temperature=temperature,
        )

    if chosen == "openrouter":
        if not settings.openrouter_api_key.strip():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OPENROUTER_API_KEY is not configured",
            )
        # OpenRouter is OpenAI-compatible; keep optional until wired deeply.
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OpenRouter support requires langchain-openai",
            ) from exc
        # OpenRouter OpenAI-compatible client; enable Qwen reasoning the same
        # way as raw OpenAI SDK: extra_body={"reasoning": {"enabled": True}}.
        return ChatOpenAI(
            model=model_name or "qwen/qwen4-max",
            api_key=settings.openrouter_api_key,
            base_url="https://openrouter.ai/api/v1",
            temperature=temperature,
            # Avoid OpenRouter 402 when the client default max_tokens is huge.
            max_tokens=8192,
            extra_body={"reasoning": {"enabled": True}},
            default_headers={
                "HTTP-Referer": "https://insightflow.local",
                "X-Title": "InsightFlow AI",
            },
        )

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported LLM provider: {chosen}",
    )
