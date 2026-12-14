"""Reuse must not replay failed / incomplete analysis answers."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from uuid import uuid4

from app.analysis import memory as memory_mod


class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeSession:
    def __init__(self, rows):
        self._rows = rows

    async def execute(self, _stmt):
        return _FakeResult(self._rows)


def _msg(role: str, content: str, meta: dict | None = None):
    return SimpleNamespace(role=role, content=content, meta=meta or {})


def test_skips_failed_prior_answer() -> None:
    question = "Which products incurred the highest total cost?"
    rows = [
        _msg("user", question),
        _msg(
            "assistant",
            "I could not complete the analysis because no pandas result was produced.",
            {
                "analysis_failed": True,
                "query_result": {},
            },
        ),
        _msg("user", question),
    ]
    found = asyncio.run(
        memory_mod.find_reusable_answer(
            _FakeSession(rows), conversation_id=uuid4(), question=question
        )
    )
    assert found is None


def test_reuses_successful_prior_answer() -> None:
    question = "Total cost by segment?"
    rows = [
        _msg("user", question),
        _msg(
            "assistant",
            "Enterprise spent 100 and SMB spent 40.",
            {
                "query_result": {
                    "code": "result = 1",
                    "result": {"type": "scalar", "value": 1},
                }
            },
        ),
        _msg("user", question),
    ]
    found = asyncio.run(
        memory_mod.find_reusable_answer(
            _FakeSession(rows), conversation_id=uuid4(), question=question
        )
    )
    assert found is not None
    assert "Enterprise spent 100" in found["content"]
