"""LangGraph checkpointer for short-term thread state (HITL resume)."""

from __future__ import annotations

import logging
import threading
from typing import Any

from langgraph.checkpoint.memory import MemorySaver

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_checkpointer: Any | None = None
_postgres_pool: Any | None = None


def _postgres_conninfo() -> str:
    """Libpq URL for PostgresSaver — direct DB (not transaction pooler)."""
    settings = get_settings()
    # Prepared statements / long sessions need direct :5432, not PgBouncer :6543.
    url = settings.resolved_database_url_direct.strip()
    if not url:
        return ""
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    # Drop SQLAlchemy dialect suffixes if present.
    url = url.replace("postgresql+psycopg://", "postgresql://", 1)
    url = url.replace("postgresql+asyncpg://", "postgresql://", 1)
    return url


def _build_postgres_checkpointer() -> Any | None:
    global _postgres_pool
    conninfo = _postgres_conninfo()
    if not conninfo:
        return None
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg_pool import ConnectionPool

        pool = ConnectionPool(
            conninfo=conninfo,
            kwargs={"autocommit": True},
            min_size=1,
            max_size=4,
            open=True,
        )
        saver = PostgresSaver(pool)
        saver.setup()
        _postgres_pool = pool
        logger.info("LangGraph checkpointer: PostgresSaver")
        return saver
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Postgres checkpointer unavailable (%s); using MemorySaver",
            exc,
        )
        return None


def get_checkpointer() -> Any:
    """
    Process-wide checkpointer.

    Prefers Postgres when LANGGRAPH_CHECKPOINT=postgres (default) and DB is
    reachable; otherwise MemorySaver (fine for single-process HITL demos).
    """
    global _checkpointer
    if _checkpointer is not None:
        return _checkpointer
    with _lock:
        if _checkpointer is not None:
            return _checkpointer
        settings = get_settings()
        backend = (settings.langgraph_checkpoint or "postgres").strip().lower()
        if backend == "postgres":
            saver = _build_postgres_checkpointer()
            if saver is not None:
                _checkpointer = saver
                return _checkpointer
        _checkpointer = MemorySaver()
        logger.info("LangGraph checkpointer: MemorySaver")
        return _checkpointer


def reset_checkpointer_for_tests() -> None:
    """Drop cached checkpointer (unit tests only)."""
    global _checkpointer, _postgres_pool
    with _lock:
        if _postgres_pool is not None:
            try:
                _postgres_pool.close()
            except Exception:  # noqa: BLE001
                pass
        _postgres_pool = None
        _checkpointer = None
