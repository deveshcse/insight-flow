"""Tests for PDF follow-up query rewriting, date-aware prompts, and duration math."""

from __future__ import annotations

import json
import logging
import re
from datetime import date
from types import SimpleNamespace

from app.services.pdf_rag import query_rewrite
from app.services.pdf_rag.answer import build_pdf_rag_system_prompt
from app.services.pdf_rag.corpus import build_pdf_corpus
from app.services.pdf_rag.experience_duration import calculate_experience_duration
from app.services.pdf_rag.tool_loop import build_pdf_tool_system_prompt
from app.services.pdf_rag.tools import build_pdf_tools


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


def test_duration_helper_counts_present_merges_overlaps_and_excludes_internships() -> None:
    fixed_today = date(2026, 12, 4)
    roles = [
        {
            "role": "Software Intern",
            "company": "Alpha",
            "start": "Jan 2024",
            "end_or_present": "Jun 2024",
            "type": "internship",
        },
        {
            "role": "Engineer",
            "company": "Beta",
            "start": "Apr 2024",
            "end_or_present": "Sep 2024",
            "type": "full-time",
        },
        {
            "role": "Senior Engineer",
            "company": "Gamma",
            "start": "Mar 2026",
            "end_or_present": "Present",
            "type": "full-time",
        },
    ]

    result = calculate_experience_duration(roles, today=fixed_today)

    assert result["as_of"] == "2026-12-04"
    # Alpha (Jan-Jun 2024) + Beta (Apr-Sep 2024) merge to Jan-Sep 2024 = 9.0 months
    # Gamma (Mar 2026 - 2026-12-04) = 9.1 months -> merged total = 18.1 months
    assert result["roles"][0]["months"] == 6.0
    assert result["roles"][1]["months"] == 6.0
    assert 9.0 <= result["roles"][2]["months"] <= 9.2
    assert 18.0 <= result["total_months_including_internships"] <= 18.2
    # Professional only: Beta (6.0) + Gamma (9.1) = 15.1 months
    assert 15.0 <= result["total_months_excluding_internships"] <= 15.2


def test_regression_resume_dates_as_of_2026_12_04() -> None:
    fixed_today = date(2026, 12, 4)
    roles = [
        {
            "role": "Software Intern",
            "company": "Co 1",
            "start": "Jan 2024",
            "end_or_present": "Jun 2024",
            "type": "internship",
        },
        {
            "role": "Engineering Intern",
            "company": "Co 2",
            "start": "Jan 2025",
            "end_or_present": "Aug 2025",
            "type": "internship",
        },
        {
            "role": "Software Engineer",
            "company": "Co 3",
            "start": "Sep 2025",
            "end_or_present": "Dec 2025",
            "type": "full-time",
        },
        {
            "role": "Freelance Developer",
            "company": "Self",
            "start": "Mar 2026",
            "end_or_present": "Present",
            "type": "freelance",
        },
    ]

    result = calculate_experience_duration(roles, today=fixed_today)

    assert 26.5 <= result["total_months_including_internships"] <= 27.5
    assert 12.5 <= result["total_months_excluding_internships"] <= 13.5


def test_system_prompts_inject_iso_date_and_present_rule() -> None:
    for prompt in (build_pdf_rag_system_prompt(), build_pdf_tool_system_prompt()):
        assert re.search(r"Current date: \d{4}-\d{2}-\d{2} \([^)]+\)\.", prompt)
        assert "Present" in prompt
        assert "Till date" in prompt
        assert "internships" in prompt.lower()


def test_experience_duration_tool_is_registered() -> None:
    corpus = build_pdf_corpus(
        [], filename_by_id={"doc-1": "resume.pdf"}, embed_query=lambda _t: [1.0]
    )
    tools = {t.name: t for t in build_pdf_tools(corpus)}
    assert "calculate_experience_duration" in tools
    raw = tools["calculate_experience_duration"].invoke(
        {
            "roles": [
                {
                    "role": "Engineer",
                    "company": "Acme",
                    "start": "Jan 2025",
                    "end_or_present": "Jun 2025",
                    "type": "full-time",
                }
            ]
        }
    )
    parsed = json.loads(raw)
    assert parsed["total_months_including_internships"] == 6.0
    assert parsed["total_months_excluding_internships"] == 6.0
