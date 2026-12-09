"""Lightweight suggestion-only AG-UI path (skips STEP 0 + full graph)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

from ag_ui.core import (
    CustomEvent,
    RunFinishedEvent,
    RunFinishedSuccessOutcome,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)

from app.agents.suggestions import suggest_starter_questions
from app.analysis import repository as conversation_repo
from app.analysis.agui.context import AguiRunContext
from app.analysis.agui.steps import STEP_PROGRESS_DETAIL
from app.documents.service import build_analysis_profile


def format_suggestions_answer(
    *, filenames: list[str], suggestions: list[dict[str, str]]
) -> str:
    files = ", ".join(filenames) if filenames else "your CSV"
    if not suggestions:
        return (
            f"I looked at {files} but could not propose questions yet. "
            "Try asking a specific analysis question."
        )
    lines = [
        f"Here are useful questions you can ask about {files}:",
        "",
    ]
    for index, item in enumerate(suggestions, start=1):
        q = str(item.get("question") or "").strip()
        if not q:
            continue
        lines.append(f"{index}. {q}")
    lines.append("")
    lines.append(
        "Data notes: skipped the full analysis pipeline for this request "
        "(suggestion-only). Pick one of the questions above to run analysis."
    )
    return "\n".join(lines)


def _collect_suggestions(ctx: AguiRunContext) -> list[dict[str, str]]:
    suggestions: list[dict[str, str]] = []
    for doc in ctx.docs:
        try:
            suggestions.extend(
                suggest_starter_questions(
                    filename=doc.filename,
                    profile=build_analysis_profile(doc),
                )
            )
        except Exception:  # noqa: BLE001
            continue
    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for item in suggestions:
        q = str(item.get("question") or "").strip()
        if not q or q.lower() in seen:
            continue
        seen.add(q.lower())
        unique.append(item)
        if len(unique) >= 5:
            break
    return unique


async def stream_suggestion_path(ctx: AguiRunContext) -> AsyncIterator[str]:
    """Emit discovery + synthesizer events for suggest_questions intent."""
    encode = ctx.encode
    tracker = ctx.tracker
    primary = ctx.primary
    conversation = ctx.conversation

    for chunk in tracker.start(
        "discovery",
        detail=(
            "Suggestion request detected — using saved "
            "column profiles (no full prep / pandas run)"
        ),
    ):
        yield chunk

    unique = _collect_suggestions(ctx)
    for chunk in tracker.finish(
        "discovery",
        metadata={
            "detail": (
                f"Profile ready · {len(ctx.docs)} file(s) · skipped heavy STEP 0"
            )
        },
    ):
        yield chunk

    for chunk in tracker.start(
        "synthesizer", detail=STEP_PROGRESS_DETAIL["synthesizer"]
    ):
        yield chunk

    answer = format_suggestions_answer(
        filenames=ctx.filenames, suggestions=unique
    )
    message_id = str(uuid4())
    yield encode(TextMessageStartEvent(message_id=message_id, role="assistant"))
    yield encode(TextMessageContentEvent(message_id=message_id, delta=answer))
    yield encode(TextMessageEndEvent(message_id=message_id))
    if unique:
        yield encode(
            CustomEvent(name="suggestions", value={"suggestions": unique})
        )

    step_meta = [
        {
            "agent": "discovery",
            "status": "completed",
            "detail": "Suggestion-only path · saved profiles",
        },
        {
            "agent": "synthesizer",
            "status": "completed",
            "detail": f"{len(unique)} suggestion(s)",
        },
    ]
    for chunk in tracker.finish(
        "synthesizer",
        metadata={"detail": f"{len(unique)} suggestion(s)"},
    ):
        yield chunk

    await conversation_repo.add_message(
        ctx.session,
        conversation=conversation,
        role="assistant",
        content=answer,
        meta={
            "intent": "suggest_questions",
            "suggestions": unique,
            "steps": step_meta,
            "document_ids": ctx.document_ids,
            "filenames": ctx.filenames,
            "lightweight": True,
        },
        message_id=UUID(message_id),
    )
    await ctx.session.commit()
    yield encode(
        RunFinishedEvent(
            thread_id=ctx.thread_id,
            run_id=ctx.run_id,
            result={
                "conversation_id": str(conversation.id),
                "thread_id": ctx.thread_id,
                "document_id": str(primary.id),
                "document_ids": ctx.document_ids,
                "created": ctx.created_new,
                "intent": "suggest_questions",
                "suggestions": unique,
                "steps": step_meta,
            },
            outcome=RunFinishedSuccessOutcome(),
        )
    )
