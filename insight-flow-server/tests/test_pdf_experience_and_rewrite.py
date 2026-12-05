"""Tests for PDF follow-up query rewriting, date-aware prompts, and date-range math."""

from __future__ import annotations

import json
import logging
import re
from datetime import date
from types import SimpleNamespace

from app.documents.pdf_rag import query_rewrite
from app.documents.pdf_rag.answer import build_pdf_rag_system_prompt
from app.documents.pdf_rag.corpus import build_pdf_corpus
from app.documents.pdf_rag.date_ranges import calculate_date_ranges
from app.documents.pdf_rag.tool_loop import build_pdf_tool_system_prompt
from app.documents.pdf_rag.tools import build_pdf_tools


def test_rewriter_turns_followup_into_standalone_experience_query(
    monkeypatch, caplog
) -> None:
    seen_prompts: list[str] = []

    class FakeRewriteModel:
        def invoke(self, messages):
            seen_prompts.append(str(messages[-1].content))
            return SimpleNamespace(
                content="What is his total work experience as of today?"
            )

    monkeypatch.setattr(
        query_rewrite, "get_chat_model", lambda **_kwargs: FakeRewriteModel()
    )
    history = [
        {"role": "user", "content": "how much experience he has"},
        {"role": "assistant", "content": "He has 4 roles listed on his resume."},
    ]

    with caplog.at_level(logging.DEBUG, logger=query_rewrite.__name__):
        rewritten = query_rewrite.rewrite_followup_query("count it on today", history)

    assert "total work experience" in rewritten.lower()
    assert "today" in rewritten.lower()
    assert len(seen_prompts) == 1
    assert "how much experience he has" in seen_prompts[0]
    assert "count it on today" in seen_prompts[0]
    assert any(
        "original='count it on today'" in rec.message
        and "rewritten=" in rec.message
        for rec in caplog.records
    )


def test_rewriter_skips_when_history_empty(monkeypatch) -> None:
    called = False

    def _should_not_run(**_kwargs):
        nonlocal called
        called = True
        raise AssertionError("Rewriter must not call LLM without history")

    monkeypatch.setattr(query_rewrite, "get_chat_model", _should_not_run)

    assert query_rewrite.rewrite_followup_query("how much experience?", []) == (
        "how much experience?"
    )
    assert called is False


def test_rewriter_falls_back_to_original_on_error(monkeypatch) -> None:
    class FailingModel:
        def invoke(self, _messages):
            raise RuntimeError("provider timeout")

    monkeypatch.setattr(
        query_rewrite, "get_chat_model", lambda **_kwargs: FailingModel()
    )
    history = [{"role": "user", "content": "how much experience he has"}]

    assert (
        query_rewrite.rewrite_followup_query("count it on today", history)
        == "count it on today"
    )


def test_date_ranges_counts_present_merges_overlaps_and_filters_categories() -> None:
    fixed_today = date(2026, 12, 4)
    ranges = [
        {
            "label": "Software Intern at Alpha",
            "start": "Jan 2024",
            "end_or_present": "Jun 2024",
            "category": "internship",
        },
        {
            "label": "Engineer at Beta",
            "start": "Apr 2024",
            "end_or_present": "Sep 2024",
            "category": "full-time",
        },
        {
            "label": "Senior Engineer at Gamma",
            "start": "Mar 2026",
            "end_or_present": "Present",
            "category": "full-time",
        },
    ]

    result = calculate_date_ranges(
        ranges, exclude_categories=["internship"], today=fixed_today
    )

    assert result["as_of"] == "2026-12-04"
    # Alpha (Jan-Jun 2024) + Beta (Apr-Sep 2024) merge to Jan-Sep 2024 = 9.0 months
    # Gamma (Mar 2026 - 2026-12-04) = 9.1 months -> merged total = 18.1 months
    assert result["items"][0]["months"] == 6.0
    assert result["items"][1]["months"] == 6.0
    assert 9.0 <= result["items"][2]["months"] <= 9.2
    assert 18.0 <= result["total_months"] <= 18.2
    # Excluding internship: Beta (6.0) + Gamma (9.1) = 15.1 months
    assert 15.0 <= result["total_months_excluding"] <= 15.2
    assert result["by_category"]["internship"]["months"] == 6.0


def test_regression_resume_dates_as_of_2026_12_04() -> None:
    fixed_today = date(2026, 12, 4)
    ranges = [
        {
            "label": "Software Intern (Co 1)",
            "start": "Jan 2024",
            "end_or_present": "Jun 2024",
            "category": "internship",
        },
        {
            "label": "Engineering Intern (Co 2)",
            "start": "Jan 2025",
            "end_or_present": "Aug 2025",
            "category": "internship",
        },
        {
            "label": "Software Engineer (Co 3)",
            "start": "Sep 2025",
            "end_or_present": "Dec 2025",
            "category": "full-time",
        },
        {
            "label": "Freelance Developer (Self)",
            "start": "Mar 2026",
            "end_or_present": "Present",
            "category": "freelance",
        },
    ]

    result = calculate_date_ranges(
        ranges, exclude_categories=["internship"], today=fixed_today
    )

    assert 26.5 <= result["total_months"] <= 27.5
    assert 12.5 <= result["total_months_excluding"] <= 13.5


def test_system_prompts_inject_iso_date_and_present_rule() -> None:
    for prompt in (build_pdf_rag_system_prompt(), build_pdf_tool_system_prompt()):
        assert re.search(r"Current date: \d{4}-\d{2}-\d{2} \([^)]+\)\.", prompt)
        assert "Present" in prompt
        assert "Till date" in prompt


def test_calculate_date_ranges_tool_is_registered() -> None:
    corpus = build_pdf_corpus(
        [], filename_by_id={"doc-1": "contract.pdf"}, embed_query=lambda _t: [1.0]
    )
    tools = {t.name: t for t in build_pdf_tools(corpus)}
    assert "calculate_date_ranges" in tools
    raw = tools["calculate_date_ranges"].invoke(
        {
            "ranges": [
                {
                    "label": "Phase 1",
                    "start": "Jan 2025",
                    "end_or_present": "Jun 2025",
                    "category": "build",
                }
            ]
        }
    )
    parsed = json.loads(raw)
    assert parsed["total_months"] == 6.0
    assert parsed["by_category"]["build"]["months"] == 6.0
