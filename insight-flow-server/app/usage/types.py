"""In-memory drafts for one metered ask (never touches the DB)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID


@dataclass(slots=True)
class UsageEventDraft:
    call_kind: str
    provider: str
    model: str
    key_source: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    estimated_cost_usd: Decimal | None = None
    latency_ms: int | None = None


@dataclass
class UsageRunBuffer:
    run_id: str
    user_id: UUID
    conversation_id: UUID | None = None
    message_id: UUID | None = None
    ask_path: str = "unknown"
    primary_provider: str | None = None
    primary_model: str | None = None
    events: list[UsageEventDraft] = field(default_factory=list)
