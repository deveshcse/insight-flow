"""Request-scoped usage buffer — append-only; never raises to callers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from uuid import UUID

from app.usage.types import UsageEventDraft, UsageRunBuffer

_usage_run: ContextVar[UsageRunBuffer | None] = ContextVar(
    "llm_usage_run", default=None
)


@contextmanager
def usage_run_scope(buf: UsageRunBuffer | None) -> Iterator[None]:
    """Bind an existing buffer (e.g. in a thread-pool worker)."""
    if buf is None:
        yield
        return
    token = _usage_run.set(buf)
    try:
        yield
    finally:
        _usage_run.reset(token)


def begin_usage_run(
    *,
    run_id: str,
    user_id: UUID,
    ask_path: str = "unknown",
    primary_provider: str | None = None,
    primary_model: str | None = None,
    conversation_id: UUID | None = None,
) -> Token:
    buf = UsageRunBuffer(
        run_id=str(run_id),
        user_id=user_id,
        conversation_id=conversation_id,
        ask_path=ask_path or "unknown",
        primary_provider=primary_provider,
        primary_model=primary_model,
    )
    return _usage_run.set(buf)


def reset_usage_run(token: Token) -> None:
    _usage_run.reset(token)


def get_usage_run() -> UsageRunBuffer | None:
    return _usage_run.get()


def set_usage_ask_path(ask_path: str) -> None:
    buf = _usage_run.get()
    if buf is not None and ask_path:
        buf.ask_path = ask_path


def note_usage_conversation(conversation_id: UUID) -> None:
    buf = _usage_run.get()
    if buf is not None:
        buf.conversation_id = conversation_id


def note_usage_assistant_message(
    message_id: UUID, *, conversation_id: UUID | None = None
) -> None:
    buf = _usage_run.get()
    if buf is None:
        return
    buf.message_id = message_id
    if conversation_id is not None:
        buf.conversation_id = conversation_id


def record_usage_event(event: UsageEventDraft) -> None:
    """Best-effort append; silent no-op when no run is bound."""
    try:
        buf = _usage_run.get()
        if buf is None:
            return
        buf.events.append(event)
        if event.call_kind == "chat":
            if not buf.primary_provider:
                buf.primary_provider = event.provider
            if not buf.primary_model:
                buf.primary_model = event.model
    except Exception:  # noqa: BLE001
        return


def take_usage_snapshot() -> UsageRunBuffer | None:
    """Detach and clear the active buffer for a background flush."""
    buf = _usage_run.get()
    if buf is None:
        return None
    _usage_run.set(None)
    return buf
