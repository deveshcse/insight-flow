"""Persist usage run rollup + per-call events in one transaction."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.usage.models import LlmUsageEvent, LlmUsageRun
from app.usage.types import UsageEventDraft, UsageRunBuffer


def _sum_tokens(events: list[UsageEventDraft], field: str) -> int | None:
    values = [getattr(e, field) for e in events if getattr(e, field) is not None]
    if not values:
        return None
    return int(sum(values))


def _sum_cost(events: list[UsageEventDraft]) -> Decimal | None:
    values = [e.estimated_cost_usd for e in events if e.estimated_cost_usd is not None]
    if not values:
        return None
    return sum(values, Decimal("0")).quantize(Decimal("0.000001"))


def _sum_cost_for_source(
    events: list[UsageEventDraft], key_source: str
) -> Decimal | None:
    subset = [e for e in events if e.key_source == key_source]
    return _sum_cost(subset)


async def insert_usage_snapshot(
    session: AsyncSession, snapshot: UsageRunBuffer
) -> LlmUsageRun:
    events = list(snapshot.events)
    run = LlmUsageRun(
        id=uuid4(),
        run_id=snapshot.run_id,
        user_id=snapshot.user_id,
        conversation_id=snapshot.conversation_id,
        message_id=snapshot.message_id,
        ask_path=snapshot.ask_path or "unknown",
        primary_provider=snapshot.primary_provider,
        primary_model=snapshot.primary_model,
        chat_call_count=sum(1 for e in events if e.call_kind == "chat"),
        embed_call_count=sum(1 for e in events if e.call_kind == "embedding"),
        input_tokens=_sum_tokens(events, "input_tokens"),
        output_tokens=_sum_tokens(events, "output_tokens"),
        total_tokens=_sum_tokens(events, "total_tokens"),
        estimated_cost_usd=_sum_cost(events),
        server_cost_usd=_sum_cost_for_source(events, "server"),
        byok_cost_usd=_sum_cost_for_source(events, "byok"),
    )
    session.add(run)
    for draft in events:
        session.add(
            LlmUsageEvent(
                id=uuid4(),
                usage_run_id=run.id,
                run_id=snapshot.run_id,
                user_id=snapshot.user_id,
                conversation_id=snapshot.conversation_id,
                message_id=snapshot.message_id,
                call_kind=draft.call_kind,
                provider=draft.provider,
                model=draft.model,
                key_source=draft.key_source,
                input_tokens=draft.input_tokens,
                output_tokens=draft.output_tokens,
                total_tokens=draft.total_tokens,
                estimated_cost_usd=draft.estimated_cost_usd,
                latency_ms=draft.latency_ms,
            )
        )
    await session.flush()
    return run
