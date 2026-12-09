"""Fire-and-forget flush — never blocks or fails the ask path."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.usage.buffer import take_usage_snapshot
from app.usage.types import UsageRunBuffer

logger = logging.getLogger(__name__)

# Keep strong refs until done (asyncio may GC unreferenced tasks).
_pending_flush_tasks: set[asyncio.Task[Any]] = set()


def schedule_usage_flush() -> None:
    """Snapshot the active buffer and persist on a background task."""
    try:
        snapshot = take_usage_snapshot()
    except Exception:  # noqa: BLE001
        logger.exception("usage snapshot failed")
        return
    if snapshot is None:
        return
    # Zero-LLM paths (chat/reuse) still useful for ask volume / conversion.
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    try:
        task = loop.create_task(_flush_usage_snapshot(snapshot))
        _pending_flush_tasks.add(task)
        task.add_done_callback(_pending_flush_tasks.discard)
    except Exception:  # noqa: BLE001
        logger.exception("usage flush schedule failed")


async def _flush_usage_snapshot(snapshot: UsageRunBuffer) -> None:
    try:
        from app.db.session import AsyncSessionLocal
        from app.usage.repository import insert_usage_snapshot

        if AsyncSessionLocal is None:
            return
        async with AsyncSessionLocal() as session:
            await insert_usage_snapshot(session, snapshot)
            await session.commit()
    except Exception:  # noqa: BLE001
        logger.exception(
            "usage flush failed run_id=%s events=%s",
            snapshot.run_id,
            len(snapshot.events),
        )
