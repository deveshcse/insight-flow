"""Embedding helpers for semantic question similarity."""

from __future__ import annotations

from fastapi import HTTPException, status
from langchain_core.embeddings import Embeddings

from app.core.config import Settings, get_settings
from app.llm.resolve_key import resolve_api_credentials


def get_embeddings(*, settings: Settings | None = None) -> Embeddings:
    settings = settings or get_settings()
    try:
        api_key, _extras = resolve_api_credentials("google", settings=settings)
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "No Google API key for embeddings. "
                "Add a Gemini key in Settings, or set GOOGLE_API_KEY."
            ),
        ) from None
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    model = (settings.embedding_model or "models/gemini-embedding-001").strip()
    return GoogleGenerativeAIEmbeddings(
        model=model,
        google_api_key=api_key,
    )
