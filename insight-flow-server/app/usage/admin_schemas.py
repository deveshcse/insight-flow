"""Admin API shapes for LLM usage / COGS pricing analysis."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class UsageMoneyTotals(BaseModel):
    estimated_cost_usd: float | None = None
    server_cost_usd: float | None = None
    byok_cost_usd: float | None = None


class UsageAskPathRow(BaseModel):
    ask_path: str
    ask_count: int
    server_cost_usd: float | None = None
    byok_cost_usd: float | None = None
    avg_server_cost_usd: float | None = None


class UsageModelRow(BaseModel):
    provider: str
    model: str
    call_kind: str
    call_count: int
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost_usd: float | None = None
    server_cost_usd: float | None = None


class UsageSummaryResponse(BaseModel):
    ask_count: int
    distinct_users: int
    chat_call_count: int
    embed_call_count: int
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    totals: UsageMoneyTotals
    avg_server_cost_usd: float | None = None
    p50_server_cost_usd: float | None = None
    p90_server_cost_usd: float | None = None
    by_ask_path: list[UsageAskPathRow] = Field(default_factory=list)
    by_model: list[UsageModelRow] = Field(default_factory=list)


class UsageUserRow(BaseModel):
    user_id: UUID
    email: str
    name: str | None
    ask_count: int
    chat_call_count: int
    embed_call_count: int
    server_cost_usd: float | None = None
    byok_cost_usd: float | None = None
    avg_server_cost_usd: float | None = None
    last_ask_at: datetime | None = None


class UsageUserListResponse(BaseModel):
    items: list[UsageUserRow]


class UsageRunRow(BaseModel):
    id: UUID
    run_id: str
    user_id: UUID
    user_email: str
    user_name: str | None
    conversation_id: UUID | None
    message_id: UUID | None
    ask_path: str
    primary_provider: str | None
    primary_model: str | None
    chat_call_count: int
    embed_call_count: int
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    estimated_cost_usd: float | None
    server_cost_usd: float | None
    byok_cost_usd: float | None
    created_at: datetime


class UsageRunListResponse(BaseModel):
    items: list[UsageRunRow]
