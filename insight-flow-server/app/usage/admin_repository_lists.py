"""Per-user and per-ask list queries for admin usage views."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.usage.admin_repository import as_int, money
from app.usage.models import LlmUsageRun


async def fetch_users_usage(session: AsyncSession) -> list[dict[str, Any]]:
    stmt = (
        select(
            User.id,
            User.email,
            User.name,
            func.count(LlmUsageRun.id),
            func.coalesce(func.sum(LlmUsageRun.chat_call_count), 0),
            func.coalesce(func.sum(LlmUsageRun.embed_call_count), 0),
            func.sum(LlmUsageRun.server_cost_usd),
            func.sum(LlmUsageRun.byok_cost_usd),
            func.avg(LlmUsageRun.server_cost_usd),
            func.max(LlmUsageRun.created_at),
        )
        .join(LlmUsageRun, LlmUsageRun.user_id == User.id)
        .group_by(User.id, User.email, User.name)
        .order_by(func.sum(LlmUsageRun.server_cost_usd).desc().nulls_last())
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "user_id": r[0],
            "email": str(r[1]),
            "name": r[2],
            "ask_count": int(r[3] or 0),
            "chat_call_count": int(r[4] or 0),
            "embed_call_count": int(r[5] or 0),
            "server_cost_usd": money(r[6]),
            "byok_cost_usd": money(r[7]),
            "avg_server_cost_usd": money(r[8]),
            "last_ask_at": r[9],
        }
        for r in rows
    ]


def _runs_base() -> Select[Any]:
    return (
        select(
            LlmUsageRun.id,
            LlmUsageRun.run_id,
            LlmUsageRun.user_id,
            User.email,
            User.name,
            LlmUsageRun.conversation_id,
            LlmUsageRun.message_id,
            LlmUsageRun.ask_path,
            LlmUsageRun.primary_provider,
            LlmUsageRun.primary_model,
            LlmUsageRun.chat_call_count,
            LlmUsageRun.embed_call_count,
            LlmUsageRun.input_tokens,
            LlmUsageRun.output_tokens,
            LlmUsageRun.total_tokens,
            LlmUsageRun.estimated_cost_usd,
            LlmUsageRun.server_cost_usd,
            LlmUsageRun.byok_cost_usd,
            LlmUsageRun.created_at,
        )
        .join(User, User.id == LlmUsageRun.user_id)
        .order_by(LlmUsageRun.created_at.desc())
    )


async def fetch_recent_runs(
    session: AsyncSession,
    *,
    user_id: UUID | None = None,
    ask_path: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    stmt = _runs_base().limit(max(1, min(limit, 500)))
    if user_id is not None:
        stmt = stmt.where(LlmUsageRun.user_id == user_id)
    if ask_path:
        stmt = stmt.where(LlmUsageRun.ask_path == ask_path)
    rows = (await session.execute(stmt)).all()
    return [
        {
            "id": r[0],
            "run_id": r[1],
            "user_id": r[2],
            "user_email": str(r[3]),
            "user_name": r[4],
            "conversation_id": r[5],
            "message_id": r[6],
            "ask_path": r[7],
            "primary_provider": r[8],
            "primary_model": r[9],
            "chat_call_count": int(r[10] or 0),
            "embed_call_count": int(r[11] or 0),
            "input_tokens": as_int(r[12]),
            "output_tokens": as_int(r[13]),
            "total_tokens": as_int(r[14]),
            "estimated_cost_usd": money(r[15]),
            "server_cost_usd": money(r[16]),
            "byok_cost_usd": money(r[17]),
            "created_at": r[18],
        }
        for r in rows
    ]
