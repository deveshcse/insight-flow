"""SQL aggregations for admin usage summary (totals / path / model)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.usage.models import LlmUsageEvent, LlmUsageRun


def money(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def as_int(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


async def fetch_run_totals(session: AsyncSession) -> dict[str, Any]:
    stmt = select(
        func.count(LlmUsageRun.id),
        func.count(func.distinct(LlmUsageRun.user_id)),
        func.coalesce(func.sum(LlmUsageRun.chat_call_count), 0),
        func.coalesce(func.sum(LlmUsageRun.embed_call_count), 0),
        func.sum(LlmUsageRun.input_tokens),
        func.sum(LlmUsageRun.output_tokens),
        func.sum(LlmUsageRun.total_tokens),
        func.sum(LlmUsageRun.estimated_cost_usd),
        func.sum(LlmUsageRun.server_cost_usd),
        func.sum(LlmUsageRun.byok_cost_usd),
        func.avg(LlmUsageRun.server_cost_usd),
        func.percentile_cont(0.5).within_group(LlmUsageRun.server_cost_usd),
        func.percentile_cont(0.9).within_group(LlmUsageRun.server_cost_usd),
    )
    row = (await session.execute(stmt)).one()
    return {
        "ask_count": int(row[0] or 0),
        "distinct_users": int(row[1] or 0),
        "chat_call_count": int(row[2] or 0),
        "embed_call_count": int(row[3] or 0),
        "input_tokens": as_int(row[4]),
        "output_tokens": as_int(row[5]),
        "total_tokens": as_int(row[6]),
        "estimated_cost_usd": money(row[7]),
        "server_cost_usd": money(row[8]),
        "byok_cost_usd": money(row[9]),
        "avg_server_cost_usd": money(row[10]),
        "p50_server_cost_usd": money(row[11]),
        "p90_server_cost_usd": money(row[12]),
    }


async def fetch_by_ask_path(session: AsyncSession) -> list[dict[str, Any]]:
    stmt = (
        select(
            LlmUsageRun.ask_path,
            func.count(LlmUsageRun.id),
            func.sum(LlmUsageRun.server_cost_usd),
            func.sum(LlmUsageRun.byok_cost_usd),
            func.avg(LlmUsageRun.server_cost_usd),
        )
        .group_by(LlmUsageRun.ask_path)
        .order_by(func.count(LlmUsageRun.id).desc())
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "ask_path": str(r[0]),
            "ask_count": int(r[1] or 0),
            "server_cost_usd": money(r[2]),
            "byok_cost_usd": money(r[3]),
            "avg_server_cost_usd": money(r[4]),
        }
        for r in rows
    ]


async def fetch_by_model(session: AsyncSession) -> list[dict[str, Any]]:
    server_cost = func.sum(
        case(
            (
                LlmUsageEvent.key_source == "server",
                LlmUsageEvent.estimated_cost_usd,
            ),
            else_=None,
        )
    )
    stmt = (
        select(
            LlmUsageEvent.provider,
            LlmUsageEvent.model,
            LlmUsageEvent.call_kind,
            func.count(LlmUsageEvent.id),
            func.sum(LlmUsageEvent.input_tokens),
            func.sum(LlmUsageEvent.output_tokens),
            func.sum(LlmUsageEvent.estimated_cost_usd),
            server_cost,
        )
        .group_by(
            LlmUsageEvent.provider,
            LlmUsageEvent.model,
            LlmUsageEvent.call_kind,
        )
        .order_by(func.count(LlmUsageEvent.id).desc())
        .limit(40)
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "provider": str(r[0]),
            "model": str(r[1]),
            "call_kind": str(r[2]),
            "call_count": int(r[3] or 0),
            "input_tokens": as_int(r[4]),
            "output_tokens": as_int(r[5]),
            "estimated_cost_usd": money(r[6]),
            "server_cost_usd": money(r[7]),
        }
        for r in rows
    ]
