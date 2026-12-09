"""Thin chat-model proxy that records usage without affecting generation."""

from __future__ import annotations

import time
from typing import Any, Iterator

from langchain_core.language_models.chat_models import BaseChatModel

from app.usage.buffer import record_usage_event
from app.usage.extract import tokens_from_result
from app.usage.pricing import estimate_cost_usd
from app.usage.types import UsageEventDraft


def wrap_chat_model(
    model: BaseChatModel,
    *,
    provider: str,
    model_name: str,
    key_source: str,
) -> BaseChatModel:
    return _MeteredChatModel(  # type: ignore[return-value]
        model,
        provider=provider,
        model_name=model_name,
        key_source=key_source,
    )


class _MeteredChatModel:
    """Delegates to the real chat model; metering failures never propagate."""

    def __init__(
        self,
        inner: BaseChatModel,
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

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        result = self._inner.invoke(*args, **kwargs)
        self._safe_record(result, started)
        return result

    async def ainvoke(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        result = await self._inner.ainvoke(*args, **kwargs)
        self._safe_record(result, started)
        return result

    def stream(self, *args: Any, **kwargs: Any) -> Iterator[Any]:
        started = time.perf_counter()
        last: Any = None
        for chunk in self._inner.stream(*args, **kwargs):
            last = chunk
            yield chunk
        self._safe_record(last, started)

    async def astream(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        last: Any = None
        async for chunk in self._inner.astream(*args, **kwargs):
            last = chunk
            yield chunk
        self._safe_record(last, started)

    def batch(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        result = self._inner.batch(*args, **kwargs)
        if isinstance(result, list) and result:
            self._safe_record(result[-1], started)
        else:
            self._safe_record(result, started)
        return result

    async def abatch(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        result = await self._inner.abatch(*args, **kwargs)
        if isinstance(result, list) and result:
            self._safe_record(result[-1], started)
        else:
            self._safe_record(result, started)
        return result

    def with_structured_output(self, *args: Any, **kwargs: Any) -> Any:
        structured = self._inner.with_structured_output(*args, **kwargs)
        return _MeteredRunnable(
            structured,
            provider=self._provider,
            model_name=self._model_name,
            key_source=self._key_source,
        )

    def _safe_record(self, result: Any, started: float) -> None:
        try:
            inp, out, total = tokens_from_result(result)
            latency_ms = int((time.perf_counter() - started) * 1000)
            cost = estimate_cost_usd(
                provider=self._provider,
                model=self._model_name,
                input_tokens=inp,
                output_tokens=out,
            )
            record_usage_event(
                UsageEventDraft(
                    call_kind="chat",
                    provider=self._provider,
                    model=self._model_name,
                    key_source=self._key_source,
                    input_tokens=inp,
                    output_tokens=out,
                    total_tokens=total,
                    estimated_cost_usd=cost,
                    latency_ms=latency_ms,
                )
            )
        except Exception:  # noqa: BLE001
            return


class _MeteredRunnable:
    def __init__(
        self,
        inner: Any,
        *,
        provider: str,
        model_name: str,
        key_source: str,
    ) -> None:
        self._inner = inner
        self._provider = provider
        self._model_name = model_name
        self._key_source = key_source

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        result = self._inner.invoke(*args, **kwargs)
        self._record_call(result, started)
        return result

    async def ainvoke(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        result = await self._inner.ainvoke(*args, **kwargs)
        self._record_call(result, started)
        return result

    def _record_call(self, result: Any, started: float) -> None:
        try:
            raw = result[1] if isinstance(result, tuple) and len(result) > 1 else result
            inp, out, total = tokens_from_result(raw)
            latency_ms = int((time.perf_counter() - started) * 1000)
            cost = estimate_cost_usd(
                provider=self._provider,
                model=self._model_name,
                input_tokens=inp,
                output_tokens=out,
            )
            record_usage_event(
                UsageEventDraft(
                    call_kind="chat",
                    provider=self._provider,
                    model=self._model_name,
                    key_source=self._key_source,
                    input_tokens=inp,
                    output_tokens=out,
                    total_tokens=total,
                    estimated_cost_usd=cost,
                    latency_ms=latency_ms,
                )
            )
        except Exception:  # noqa: BLE001
            return
