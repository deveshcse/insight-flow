"""Suggest starter / follow-up questions from a document profile."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agents.prompts import SUGGESTIONS_SYSTEM
from app.llm.provider import get_chat_model


class SuggestedQuestion(BaseModel):
    label: str = Field(description="2–4 word button label")
    question: str = Field(
        description="Full standalone question the user could type (< 25 words)"
    )


class SuggestionBatch(BaseModel):
    suggestions: list[SuggestedQuestion] = Field(
        description="Exactly 5 high-value questions grounded in the profile"
    )


class FollowUpSuggestion(BaseModel):
    next_question: SuggestedQuestion | None = Field(
        default=None,
        description="One natural next question, or null if clarifying",
    )


def _profile_payload(
    *,
    filename: str,
    profile: dict[str, Any],
) -> dict[str, Any]:
    columns = profile.get("columns") or []
    return {
        "filename": filename,
        "row_count": profile.get("row_count") or profile.get("shape", [None])[0],
        "column_count": profile.get("column_count")
        or (profile.get("shape") or [None, None])[1]
        or len(columns),
        "duplicate_row_count": profile.get("duplicate_row_count"),
        "warnings": profile.get("warnings") or [],
        "notes": profile.get("notes") or [],
        "long_format": profile.get("long_format"),
        "columns": columns[:40],
        "sample_rows": (profile.get("sample_rows") or [])[:5],
        "profile_text": profile.get("profile_text"),
    }


def suggest_starter_questions(
    *,
    filename: str,
    profile: dict[str, Any],
) -> list[dict[str, str]]:
    llm = get_chat_model(temperature=0.3)
    structured = llm.with_structured_output(SuggestionBatch)
    batch: SuggestionBatch = structured.invoke(
        [
            SystemMessage(content=SUGGESTIONS_SYSTEM),
            HumanMessage(
                content=json.dumps(
                    {
                        "mode": "starter",
                        "count": 5,
                        "profile": _profile_payload(
                            filename=filename, profile=profile
                        ),
                    },
                    default=str,
                )
            ),
        ]
    )
    out: list[dict[str, str]] = []
    for item in batch.suggestions:
        label = (item.label or "").strip()
        question = (item.question or "").strip()
        if not question:
            continue
        out.append(
            {
                "label": label or question[:40],
                "question": question,
            }
        )
        if len(out) >= 5:
            break
    return out


def suggest_follow_up(
    *,
    filename: str,
    profile: dict[str, Any],
    question: str,
    answer: str,
    asked: list[str] | None = None,
) -> dict[str, str] | None:
    llm = get_chat_model(temperature=0.3)
    structured = llm.with_structured_output(FollowUpSuggestion)
    result: FollowUpSuggestion = structured.invoke(
        [
            SystemMessage(content=SUGGESTIONS_SYSTEM),
            HumanMessage(
                content=json.dumps(
                    {
                        "mode": "follow_up",
                        "count": 1,
                        "profile": _profile_payload(
                            filename=filename, profile=profile
                        ),
                        "last_question": question,
                        "last_answer": answer[:2000],
                        "already_asked": asked or [],
                    },
                    default=str,
                )
            ),
        ]
    )
    if not result.next_question:
        return None
    label = (result.next_question.label or "").strip()
    q = (result.next_question.question or "").strip()
    if not q:
        return None
    return {"label": label or q[:40], "question": q}
