"""Lightweight intent routing for chat asks (no LLM)."""

from __future__ import annotations

import re
from typing import Literal

QuestionIntent = Literal["suggest_questions", "analysis"]

# Meta / suggestion-only asks should not run the full analysis graph.
_SUGGEST_RE = re.compile(
    r"(?:"
    r"\bsuggest(?:\s+me)?(?:\s+some)?\s+questions?\b"
    r"|\bwhat\s+(?:should|can|could)\s+i\s+ask\b"
    r"|\bgive\s+me\s+(?:some\s+)?(?:questions?|ideas)\b"
    r"|\bstarter\s+questions?\b"
    r"|\bquestion\s+ideas?\b"
    r"|\bhelp\s+me\s+(?:ask|think\s+of\s+questions?)\b"
    r"|\bwhat\s+(?:to|can\s+i)\s+ask\b"
    r"|\bpropose\s+(?:some\s+)?questions?\b"
    r")",
    re.I,
)

_ANALYSIS_RE = re.compile(
    r"\b(total|sum|average|mean|median|top\s+\d+|count|trend|chart|compare|"
    r"how\s+many|breakdown|filter|group\s+by|rank|percentage|%|vs\.?)\b",
    re.I,
)


def classify_question_intent(question: str) -> QuestionIntent:
    """Return a coarse intent for routing. Prefer analysis when unsure."""
    text = " ".join((question or "").strip().split())
    if not text:
        return "analysis"
    if not _SUGGEST_RE.search(text):
        return "analysis"
    # Hybrid: "suggest questions and also compute total sales" → full analysis.
    if _ANALYSIS_RE.search(text) and len(text) > 90:
        return "analysis"
    return "suggest_questions"
