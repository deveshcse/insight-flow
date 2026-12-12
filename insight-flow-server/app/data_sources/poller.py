"""Background poller for due report schedules (UTC)."""

from __future__ import annotations

import asyncio
import logging

from app.db.session import AsyncSessionLocal
from app.data_sources.runner import run_due_schedules

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 60


async def schedule_poll_loop(*, stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            if AsyncSessionLocal is None:
                logger.warning("Schedule poller skipped — database not configured")
            else:
                async with AsyncSessionLocal() as session:
                    count = await run_due_schedules(session)
                    if count:
                        logger.info("Processed %s due report schedule(s)", count)
        except Exception:  # noqa: BLE001
            logger.exception("Schedule poller iteration failed")
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=POLL_INTERVAL_SECONDS)
        except TimeoutError:
            continue


def start_schedule_poller() -> tuple[asyncio.Task[None], asyncio.Event]:
    stop_event = asyncio.Event()
    task = asyncio.create_task(
        schedule_poll_loop(stop_event=stop_event), name="report-schedule-poller"
    )
    return task, stop_event
