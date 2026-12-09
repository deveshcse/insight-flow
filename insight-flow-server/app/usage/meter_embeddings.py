"""Embedding proxy — counts calls; token totals when the provider exposes them."""

from __future__ import annotations

import time
from typing import Any

from langchain_core.embeddings import Embeddings

from app.usage.buffer import record_usage_event
from app.usage.pricing import estimate_cost_usd
from app.usage.types import UsageEventDraft


def wrap_embeddings(
    embeddings: Embeddings,
    *,
    provider: str,
    model_name: str,
    key_source: str,
) -> Embeddings:
    return _MeteredEmbeddings(  # type: ignore[return-value]
        embeddings,
        provider=provider,
        model_name=model_name,
        key_source=key_source,
    )


class _MeteredEmbeddings:
    def __init__(
        self,
        inner: Embeddings,
        *,
        provider: str,
        model_name: str,
        key_source: str,
    ) -> None:
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_provider", provider)
        object.__setattr__(self, "_model_name", model_name or "unknown")
        object.__setattr__(self, "_key_source", key_source)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def embed_documents(self, texts: list[str], **kwargs: Any) -> list[list[float]]:
        started = time.perf_counter()
        result = self._inner.embed_documents(texts, **kwargs)
        self._record(text_count=len(texts), char_count=sum(len(t) for t in texts), started=started)
        return result

    def embed_query(self, text: str, **kwargs: Any) -> list[float]:
        started = time.perf_counter()
        result = self._inner.embed_query(text, **kwargs)
        self._record(text_count=1, char_count=len(text or ""), started=started)
        return result

    async def aembed_documents(
        self, texts: list[str], **kwargs: Any
    ) -> list[list[float]]:
        started = time.perf_counter()
        result = await self._inner.aembed_documents(texts, **kwargs)
        self._record(text_count=len(texts), char_count=sum(len(t) for t in texts), started=started)
        return result

    async def aembed_query(self, text: str, **kwargs: Any) -> list[float]:
        started = time.perf_counter()
        result = await self._inner.aembed_query(text, **kwargs)
        self._record(text_count=1, char_count=len(text or ""), started=started)
        return result

    def _record(self, *, text_count: int, char_count: int, started: float) -> None:
        try:
            # Providers rarely return embed token usage; rough estimate for COGS.
            estimated = max(1, char_count // 4) if char_count else text_count
            cost = estimate_cost_usd(
                provider=self._provider,
                model=self._model_name,
                input_tokens=estimated,
                output_tokens=0,
            )
            record_usage_event(
                UsageEventDraft(
                    call_kind="embedding",
                    provider=self._provider,
                    model=self._model_name,
                    key_source=self._key_source,
                    input_tokens=estimated,
                    output_tokens=0,
                    total_tokens=estimated,
                    estimated_cost_usd=cost,
                    latency_ms=int((time.perf_counter() - started) * 1000),
                )
            )
        except Exception:  # noqa: BLE001
            return
