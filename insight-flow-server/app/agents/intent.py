"""Lightweight intent routing for chat asks (no LLM)."""

from __future__ import annotations

import re
from typing import Literal

QuestionIntent = Literal["suggest_questions", "conversational", "analysis"]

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

# Greetings, abuse, vagueness — reply without planner/explorer.
_CONVERSATIONAL_RE = re.compile(
    r"^(?:"
    r"hi+|hii+|hello|hey+|yo|sup|howdy|"
    r"good\s+(?:morning|afternoon|evening|night)|"
    r"thanks?(?:\s+you)?|thank\s+you|thx|ty|"
    r"ok(?:ay)?|cool|nice|great|awesome|perfect|"
    r"bye|goodbye|see\s+ya|cya|"
    r"please|yes|no|yep|nope|nah|"
    r"fuck\s*(?:you|off)?|f\s*u+|stfu|shut\s*up|"
    r"i\s+don'?t\s+know|idk|dunno|whatever|n/?a|"
    r"help(?:\s+me)?|what\s+can\s+you\s+do|who\s+are\s+you|"
    r"test|testing|asdf|lol|haha|hmm+|huh|"
    r"\?+"
    r")[.!?…]*$",
    re.I,
)


def classify_question_intent(question: str) -> QuestionIntent:
    """Return a coarse intent for routing. Prefer analysis when unsure."""
    text = " ".join((question or "").strip().split())
    if not text:
        return "analysis"
    if _SUGGEST_RE.search(text):
        # Hybrid: "suggest questions and also compute total sales" → full analysis.
        if _ANALYSIS_RE.search(text) and len(text) > 90:
            return "analysis"
        return "suggest_questions"
    if _CONVERSATIONAL_RE.match(text):
        return "conversational"
    # Short blurbs with no analysis signal still skip the heavy graph.
    if len(text) <= 24 and not _ANALYSIS_RE.search(text) and "?" not in text:
        if not re.search(
            r"\b(sales|amount|price|quantity|age|gender|category|month|"
            r"product|customer|revenue|profit|column|row|data|csv)\b",
            text,
            re.I,
        ):
            return "conversational"
    return "analysis"
