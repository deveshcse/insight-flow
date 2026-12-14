"""Persist the final assistant message and emit RunFinished."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID

from ag_ui.core import RunFinishedEvent, RunFinishedSuccessOutcome

from app.agents.agent_decision import has_usable_query_result
from app.analysis import repository as conversation_repo
from app.analysis.agui.context import AguiRunContext


async def persist_assistant_and_finish(
    ctx: AguiRunContext,
    *,
    answer: str,
    charts: list[Any],
    next_question: Any,
    message_id: str,
) -> AsyncIterator[str]:
    final_state = ctx.final_state
    used_documents = list(final_state.get("used_documents") or [])
    analysis_failed = bool(final_state.get("error")) or not has_usable_query_result(
        final_state
    )
    meta = {
        "plan_steps": final_state.get("plan_steps") or [],
        "explorer_code": final_state.get("explorer_code") or None,
        "filters_used": final_state.get("filters_used") or [],
        "query_result": final_state.get("query_result") or None,
        "charts": charts,
        "steps": final_state.get("steps") or [],
        "error": final_state.get("error") or None,
        "analysis_failed": analysis_failed,
        "critic_ok": final_state.get("critic_ok"),
        "critic_issues": final_state.get("critic_issues") or [],
        "critic_notes": final_state.get("critic_notes") or None,
        "document_id": str(ctx.primary.id),
        "document_ids": ctx.document_ids,
        "filename": ctx.primary.filename,
        "filenames": ctx.filenames,
        "used_documents": used_documents,
        "next_question": next_question,
        "pdf_citations": final_state.get("pdf_citations") or [],
        # Skip chaining: next reuse matches the original evidence-bearing turn.
        "reused": bool(final_state.get("reuse_evidence")),
    }
    await conversation_repo.add_message(
        ctx.session,
        conversation=ctx.conversation,
        role="assistant",
        content=answer,
        meta=meta,
        message_id=UUID(message_id),
    )
    await ctx.session.commit()
    yield ctx.encode(
        RunFinishedEvent(
            thread_id=ctx.thread_id,
            run_id=ctx.run_id,
            result={
                "conversation_id": str(ctx.conversation.id),
                "thread_id": ctx.thread_id,
                "document_id": str(ctx.primary.id),
                "document_ids": ctx.document_ids,
                "filename": ctx.primary.filename,
                "filenames": ctx.filenames,
                "created": ctx.created_new,
                "plan_steps": meta["plan_steps"],
                "explorer_code": meta["explorer_code"],
                "charts": charts,
                "steps": meta["steps"],
                "error": meta["error"],
                "used_documents": used_documents,
                "next_question": next_question,
                "critic_ok": meta["critic_ok"],
                "critic_issues": meta["critic_issues"],
            },
            outcome=RunFinishedSuccessOutcome(),
        )
    )
