"""Map report ORM rows to public API shapes."""

from __future__ import annotations

from app.reports.schemas import (
    ReportChartRef,
    ReportDetail,
    ReportItemPublic,
    ReportPublic,
)


def to_public(report) -> ReportPublic:
    items = report.items or []
    refs: list[ReportChartRef] = []
    for item in items:
        chart_id = (item.chart_id or "").strip() or None
        if item.message_id is None or not chart_id:
            continue
        refs.append(
            ReportChartRef(message_id=item.message_id, chart_id=chart_id)
        )
    return ReportPublic(
        id=report.id,
        title=report.title,
        created_at=report.created_at,
        updated_at=report.updated_at,
        item_count=len(items),
        chart_refs=refs,
    )


def to_detail(report) -> ReportDetail:
    items = sorted(report.items or [], key=lambda item: item.position)
    return ReportDetail(
        id=report.id,
        title=report.title,
        created_at=report.created_at,
        updated_at=report.updated_at,
        items=[ReportItemPublic.model_validate(item) for item in items],
    )
