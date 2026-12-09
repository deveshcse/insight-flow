"""Approximate USD pricing for rollups (not a billing invoice)."""

from __future__ import annotations

from decimal import Decimal

# (input_usd_per_1m, output_usd_per_1m) — update when providers change rates.
_MODEL_PRICES: dict[str, tuple[Decimal, Decimal]] = {
    "gemini-3.1-flash-lite": (Decimal("0.10"), Decimal("0.40")),
    "gemini-2.5-flash": (Decimal("0.15"), Decimal("0.60")),
    "gemini-2.5-flash-lite": (Decimal("0.10"), Decimal("0.40")),
    "gemini-2.0-flash": (Decimal("0.10"), Decimal("0.40")),
    "gpt-4o-mini": (Decimal("0.15"), Decimal("0.60")),
    "gpt-4o": (Decimal("2.50"), Decimal("10.00")),
    "claude-haiku-4-5": (Decimal("1.00"), Decimal("5.00")),
    "claude-sonnet-4-5": (Decimal("3.00"), Decimal("15.00")),
    "llama-3.3-70b-versatile": (Decimal("0.59"), Decimal("0.79")),
    "llama-3.1-8b-instant": (Decimal("0.05"), Decimal("0.08")),
    "mistral-small-latest": (Decimal("0.10"), Decimal("0.30")),
    "models/gemini-embedding-001": (Decimal("0.15"), Decimal("0")),
    "gemini-embedding-001": (Decimal("0.15"), Decimal("0")),
}

_PROVIDER_DEFAULTS: dict[str, tuple[Decimal, Decimal]] = {
    "google": (Decimal("0.15"), Decimal("0.60")),
    "openai": (Decimal("0.15"), Decimal("0.60")),
    "anthropic": (Decimal("1.00"), Decimal("5.00")),
    "groq": (Decimal("0.20"), Decimal("0.20")),
    "openrouter": (Decimal("0.50"), Decimal("1.50")),
    "mistral": (Decimal("0.10"), Decimal("0.30")),
    "azure": (Decimal("0.15"), Decimal("0.60")),
}


def estimate_cost_usd(
    *,
    provider: str,
    model: str,
    input_tokens: int | None,
    output_tokens: int | None,
) -> Decimal | None:
    if input_tokens is None and output_tokens is None:
        return None
    rates = _MODEL_PRICES.get(model.strip()) or _PROVIDER_DEFAULTS.get(
        provider.strip().lower()
    )
    if rates is None:
        return None
    in_rate, out_rate = rates
    inp = Decimal(input_tokens or 0)
    out = Decimal(output_tokens or 0)
    cost = (inp * in_rate + out * out_rate) / Decimal(1_000_000)
    return cost.quantize(Decimal("0.000001"))
