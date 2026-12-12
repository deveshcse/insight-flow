"""Execute a report schedule: answer each question and create a new Report."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.data_sources import repository as repo
from app.data_sources.claim_due import claim_due_schedules
from app.data_sources.connection import engine_for_data_source
from app.data_sources.models import ReportSchedule
from app.data_sources.schedule_time import compute_next_run_at
from app.data_sources.sql_qa import run_sql_question, schema_catalog
from app.reports import repository as report_repo

logger = logging.getLogger(__name__)


async def run_schedule(
    session: AsyncSession, *, schedule: ReportSchedule
) -> UUID | None:
    """Run all questions; return the new report id or None on total failure."""
    run = await repo.create_run(session, schedule_id=schedule.id)
    source = schedule.data_source
    engine = engine_for_data_source(source)
    report = None
    try:
        schema = schema_catalog(engine)
        stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
        report = await report_repo.create_report(
            session,
            user_id=schedule.user_id,
            title=f"{schedule.name} — {stamp}",
        )
        questions = sorted(schedule.questions, key=lambda q: q.position)
        for question_row in questions:
            result = run_sql_question(
                engine, question=question_row.question, schema=schema
            )
            await report_repo.add_item(
                session,
                report=report,
                title=str(result.get("title") or question_row.question)[:255],
                question=question_row.question,
                chart=result.get("chart") or {"type": "table", "data": []},
                data_source_id=source.id,
                data_source_name=source.name,
                answer_markdown=str(result.get("answer") or ""),
                explorer_code=str(result.get("explorer_code") or "") or None,
            )
        run.status = "succeeded"
        run.report_id = report.id
        run.finished_at = datetime.now(UTC)
        run.error = None
        schedule.last_run_at = run.finished_at
        schedule.next_run_at = compute_next_run_at(
            frequency=schedule.frequency,
            time_utc=schedule.time_utc,
            weekday=schedule.weekday,
            day_of_month=schedule.day_of_month,
            after=run.finished_at,
        )
        session.add(run)
        session.add(schedule)
        await session.commit()
        return report.id
    except Exception as exc:  # noqa: BLE001
        logger.exception("Schedule %s failed", schedule.id)
        run.status = "failed"
        run.finished_at = datetime.now(UTC)
        run.error = str(exc)[:4000]
        schedule.next_run_at = compute_next_run_at(
            frequency=schedule.frequency,
            time_utc=schedule.time_utc,
            weekday=schedule.weekday,
            day_of_month=schedule.day_of_month,
            after=run.finished_at,
        )
        session.add(run)
        session.add(schedule)
        await session.commit()
        return None
    finally:
        engine.dispose()


async def run_due_schedules(session: AsyncSession, *, limit: int = 5) -> int:
    now = datetime.now(UTC)
    due = await claim_due_schedules(session, now=now, limit=limit)
    count = 0
    for schedule in due:
        await run_schedule(session, schedule=schedule)
        count += 1
    return count
