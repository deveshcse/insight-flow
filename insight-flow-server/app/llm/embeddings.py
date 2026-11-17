"""Embedding helpers for semantic question similarity."""

from __future__ import annotations

from functools import lru_cache

from fastapi import HTTPException, status
from langchain_core.embeddings import Embeddings

from app.core.config import Settings, get_settings


@lru_cache
def get_embeddings(*, settings: Settings | None = None) -> Embeddings:
    settings = settings or get_settings()
    if not settings.google_api_key.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GOOGLE_API_KEY is not configured for embeddings",
        )
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    model = (settings.embedding_model or "models/gemini-embedding-001").strip()
    return GoogleGenerativeAIEmbeddings(
        model=model,
        google_api_key=settings.google_api_key,
    )
