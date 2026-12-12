"""HITL helpers — interrupt only when scope exceeds threshold."""

from __future__ import annotations

from typing import Any

from app.agents.scope import estimate_analysis_scope, frame_metas
from app.agents.state import CsvQAState
from app.core.config import get_settings


def needs_hitl_interrupt(state: CsvQAState) -> bool:
    """True only when an interactive approval interrupt is required."""
    if state.get("auto_approve_hitl"):
        return False
    if state.get("hitl_approved") is True:
        return False
    settings = get_settings()
    if not settings.hitl_enabled:
        return False
    scope = estimate_analysis_scope(state)
    estimated_rows = int(scope.get("estimated_rows") or 0)
    return estimated_rows >= int(settings.hitl_row_threshold)


def hitl_scope_request(state: CsvQAState) -> dict[str, Any]:
    """Build the approval interrupt payload (same shape as before)."""
    scope = estimate_analysis_scope(state)
    settings = get_settings()
    estimated_rows = int(scope.get("estimated_rows") or 0)
    threshold = int(settings.hitl_row_threshold)
    dq_warnings: list[str] = []
    for frame in frame_metas(state):
        profile = frame.get("prep_profile") or frame.get("profile") or {}
        dq = profile.get("data_quality_report") or {}
        for warning in dq.get("warnings") or []:
            dq_warnings.append(str(warning))
        for issue in dq.get("deferred") or []:
            dq_warnings.append(
                f"Deferred quality issue: {issue.get('kind')} "
                f"(risk={issue.get('risk')}, confidence={issue.get('confidence')})"
            )
    dq_note = ""
    if dq_warnings:
        dq_note = " Data-quality notes: " + "; ".join(dq_warnings[:3])
    return {
        "action": "approve_analysis",
        "reason": "approval_required",
        "title": "Approve analysis run",
        "message": (
            f"Analysis is ready to run on about {estimated_rows:,} profiled "
            f"row(s) across {scope.get('file_count', 0)} file(s). "
            "Approve to continue, or cancel."
            f"{dq_note}"
        ),
        "estimated_rows": estimated_rows,
        "threshold": threshold,
        "files": scope.get("files") or [],
        "plan_steps": scope.get("plan_steps") or [],
        "data_quality_warnings": dq_warnings[:10],
    }
