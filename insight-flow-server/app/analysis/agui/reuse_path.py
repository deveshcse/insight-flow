"""Reuse prior analysis evidence: re-verify, then rewrite the answer."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from app.agents.agent_decision import has_usable_query_result
from app.agents.nodes import critic_node
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.steps import STEP_PROGRESS_DETAIL
from app.analysis.agui.synthesizer import stream_synthesizer
from app.documents.service import build_analysis_profile


def _reuse_preamble(matched_question: str) -> str:
    short = matched_question.strip()
    if len(short) > 72:
        short = f"{short[:69]}..."
    return (
        f"Reused prior analysis for “{short}” "
        "(re-verified stored result; skipped re-running pandas).\n\n"
    )


def _doc_profile(doc: Any) -> dict[str, Any]:
    """Profile for reuse seed — no CSV download (critic/synth need meta only)."""
    try:
        profile = build_analysis_profile(doc)
        if isinstance(profile, dict) and profile:
            return profile
    except Exception:  # noqa: BLE001
        pass
    raw = getattr(doc, "profile", None)
    return raw if isinstance(raw, dict) else {}


def _frame_metas_from_ctx(ctx: AguiRunContext) -> list[dict[str, Any]]:
    sources = list(ctx.docs) if ctx.docs else list(ctx.frame_inputs)
    metas: list[dict[str, Any]] = []
    for index, source in enumerate(sources):
        alias = "df" if index == 0 else f"df{index + 1}"
        profile = _doc_profile(source)
        metas.append(
            {
                "document_id": str(getattr(source, "id", None) or getattr(source, "document_id", "") or ""),
                "filename": str(getattr(source, "filename", "") or ""),
                "alias": alias,
                "profile": profile,
                "prep_profile": profile,
            }
        )
    return metas


def build_reuse_seed_state(
    ctx: AguiRunContext, prior: dict[str, Any]
) -> dict[str, Any] | None:
    """Seed graph-like state from a prior usable query_result, or None."""
    meta = dict(prior.get("meta") or {})
    if meta.get("analysis_failed") or meta.get("cancelled") or meta.get("error"):
        return None
    if not has_usable_query_result({"query_result": meta.get("query_result")}):
        return None

    primary = ctx.primary
    frames = _frame_metas_from_ctx(ctx)
    profile: dict[str, Any] = {}
    if primary is not None and isinstance(getattr(primary, "profile", None), dict):
        profile = primary.profile
    elif frames:
        profile = frames[0].get("prep_profile") or frames[0].get("profile") or {}

    return {
        "question": ctx.question,
        "document_id": str(getattr(primary, "id", "") or ""),
        "filename": str(getattr(primary, "filename", "") or ""),
        "profile": profile,
        "prep_profile": profile,
        "frames": frames,
        "asked_questions": list(ctx.asked_questions or []),
        "analysis_status": str(profile.get("analysis_status") or "ready"),
        "data_handling": str(profile.get("data_handling") or ""),
        "include_data_handling": bool(ctx.include_data_handling),
        "plan_steps": list(meta.get("plan_steps") or []),
        "explorer_code": meta.get("explorer_code") or "",
        "filters_used": list(meta.get("filters_used") or []),
        "query_result": meta.get("query_result"),
        "used_documents": list(meta.get("used_documents") or []),
        "hitl_approved": True,
        "auto_approve_hitl": True,
        "error": "",
        "agent_round": 0,
        "agent_action": "done",
        "critic_pass": 0,
        "reuse_evidence": True,
        "steps": [
            {
                "agent": "discovery",
                "status": "completed",
                "detail": "Reused prior explorer result",
            }
        ],
    }


async def stream_reuse_path(
    ctx: AguiRunContext, prior: dict[str, Any]
) -> AsyncIterator[str]:
    """Re-verify stored evidence and regenerate the answer; else fall through."""
    ctx.reuse_completed = False
    tracker = ctx.tracker
    matched = str(prior.get("matched_question") or ctx.question)

    seed = build_reuse_seed_state(ctx, prior)
    if seed is None:
        return

    for chunk in tracker.start(
        "discovery",
        detail="Repeated question · reusing prior explorer result",
    ):
        yield chunk
    for chunk in tracker.finish(
        "discovery",
        metadata={"detail": "Prior query_result loaded · re-verify next"},
    ):
        yield chunk

    for chunk in tracker.start(
        "critic", detail=STEP_PROGRESS_DETAIL.get("critic", "Verifying…")
    ):
        yield chunk

    loop = asyncio.get_running_loop()
    try:
        critic_update = await loop.run_in_executor(None, lambda: critic_node(seed))
    except Exception:  # noqa: BLE001
        for chunk in tracker.finish(
            "critic", metadata={"detail": "Critic failed · full recalculation"}
        ):
            yield chunk
        return

    seed = {**seed, **critic_update}
    hint = str(seed.get("critic_revision_hint") or "").strip()
    if hint or not has_usable_query_result(seed):
        for chunk in tracker.finish(
            "critic",
            metadata={"detail": "Verification requested redo · full recalculation"},
        ):
            yield chunk
        return

    for chunk in tracker.finish(
        "critic",
        metadata={
            "detail": (
                "Verified OK"
                if seed.get("critic_ok")
                else "Verified with caveats · rewriting answer"
            )
        },
    ):
        yield chunk

    seed["include_data_handling"] = bool(ctx.include_data_handling)
    ctx.final_state = seed
    ctx.merged_ui_state = dict(seed)
    ctx.answer_prefix = _reuse_preamble(matched)

    async for chunk in stream_synthesizer(ctx):
        yield chunk

    ctx.reuse_completed = True
    ctx.run_completed = True
