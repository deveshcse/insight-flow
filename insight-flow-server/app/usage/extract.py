"""Pull token counts from LangChain message / chunk metadata."""

from __future__ import annotations

from typing import Any


def tokens_from_result(result: Any) -> tuple[int | None, int | None, int | None]:
    """Return (input_tokens, output_tokens, total_tokens)."""
    usage = _usage_dict(result)
    if not usage:
        return None, None, None
    inp = _as_int(
        usage.get("input_tokens")
        or usage.get("prompt_tokens")
        or usage.get("prompt_token_count")
    )
    out = _as_int(
        usage.get("output_tokens")
        or usage.get("completion_tokens")
        or usage.get("candidates_token_count")
    )
    total = _as_int(
        usage.get("total_tokens") or usage.get("total_token_count")
    )
    if total is None and (inp is not None or out is not None):
        total = (inp or 0) + (out or 0)
    return inp, out, total


def _usage_dict(result: Any) -> dict[str, Any] | None:
    if result is None:
        return None
    direct = getattr(result, "usage_metadata", None)
    parsed = _coerce_mapping(direct)
    if parsed:
        return parsed
    meta = getattr(result, "response_metadata", None)
    if isinstance(meta, dict):
        for key in ("usage", "token_usage", "usage_metadata"):
            nested = _coerce_mapping(meta.get(key))
            if nested:
                return nested
    if isinstance(result, dict):
        return _coerce_mapping(result.get("usage_metadata") or result.get("usage"))
    return None


def _coerce_mapping(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        try:
            dumped = value.model_dump()
            return dumped if isinstance(dumped, dict) else None
        except Exception:  # noqa: BLE001
            return None
    return None


def _as_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
