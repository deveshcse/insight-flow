"""Unit tests for non-blocking usage buffer / token extract / pricing."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from app.usage.buffer import (
    begin_usage_run,
    record_usage_event,
    reset_usage_run,
    take_usage_snapshot,
)
from app.usage.extract import tokens_from_result
from app.usage.pricing import estimate_cost_usd
from app.usage.types import UsageEventDraft


def test_tokens_from_usage_metadata() -> None:
    msg = SimpleNamespace(
        usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
    )
    assert tokens_from_result(msg) == (10, 5, 15)


def test_estimate_cost_known_model() -> None:
    cost = estimate_cost_usd(
        provider="google",
        model="gemini-3.1-flash-lite",
        input_tokens=1_000_000,
        output_tokens=0,
    )
    assert cost == Decimal("0.100000")


def test_buffer_records_only_when_bound() -> None:
    record_usage_event(
        UsageEventDraft(
            call_kind="chat",
            provider="google",
            model="x",
            key_source="server",
            input_tokens=1,
        )
    )
    assert take_usage_snapshot() is None

    token = begin_usage_run(run_id="r1", user_id=uuid4(), ask_path="csv")
    try:
        record_usage_event(
            UsageEventDraft(
                call_kind="chat",
                provider="google",
                model="x",
                key_source="server",
                input_tokens=3,
                output_tokens=2,
            )
        )
        snap = take_usage_snapshot()
        assert snap is not None
        assert snap.ask_path == "csv"
        assert len(snap.events) == 1
        assert snap.events[0].input_tokens == 3
    finally:
        reset_usage_run(token)
