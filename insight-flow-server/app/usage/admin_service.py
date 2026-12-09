"""Admin-facing usage aggregations for subscription pricing."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.usage import admin_repository as usage_repo
from app.usage import admin_repository_lists as usage_lists
from app.usage.admin_schemas import (
    UsageAskPathRow,
    UsageModelRow,
    UsageMoneyTotals,
    UsageRunListResponse,
    UsageRunRow,
    UsageSummaryResponse,
    UsageUserListResponse,
    UsageUserRow,
)


async def get_usage_summary(session: AsyncSession) -> UsageSummaryResponse:
    totals = await usage_repo.fetch_run_totals(session)
    by_path = await usage_repo.fetch_by_ask_path(session)
    by_model = await usage_repo.fetch_by_model(session)
    return UsageSummaryResponse(
        ask_count=totals["ask_count"],
        distinct_users=totals["distinct_users"],
        chat_call_count=totals["chat_call_count"],
        embed_call_count=totals["embed_call_count"],
        input_tokens=totals["input_tokens"],
        output_tokens=totals["output_tokens"],
        total_tokens=totals["total_tokens"],
        totals=UsageMoneyTotals(
            estimated_cost_usd=totals["estimated_cost_usd"],
            server_cost_usd=totals["server_cost_usd"],
            byok_cost_usd=totals["byok_cost_usd"],
        ),
        avg_server_cost_usd=totals["avg_server_cost_usd"],
        p50_server_cost_usd=totals["p50_server_cost_usd"],
        p90_server_cost_usd=totals["p90_server_cost_usd"],
        by_ask_path=[UsageAskPathRow(**row) for row in by_path],
        by_model=[UsageModelRow(**row) for row in by_model],
    )


async def list_usage_users(session: AsyncSession) -> UsageUserListResponse:
    rows = await usage_lists.fetch_users_usage(session)
    return UsageUserListResponse(items=[UsageUserRow(**row) for row in rows])


async def list_usage_runs(
    session: AsyncSession,
    *,
    user_id: UUID | None = None,
    ask_path: str | None = None,
    limit: int = 100,
) -> UsageRunListResponse:
    rows = await usage_lists.fetch_recent_runs(
        session, user_id=user_id, ask_path=ask_path, limit=limit
    )
    return UsageRunListResponse(items=[UsageRunRow(**row) for row in rows])
