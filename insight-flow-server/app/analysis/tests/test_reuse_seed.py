"""Evidence reuse seeds from prior query_result; never from failure meta."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from app.analysis.agui.reuse_path import build_reuse_seed_state


def _ctx(*, question: str = "Total by segment?"):
    primary = SimpleNamespace(
        id=uuid4(),
        filename="sales.csv",
        profile={"analysis_status": "ready", "data_handling": "Cleaned"},
    )
    return SimpleNamespace(
        question=question,
        primary=primary,
        docs=[primary],
        frame_inputs=[],
        asked_questions=[question],
        include_data_handling=False,
    )


def test_seed_from_usable_prior() -> None:
    prior = {
        "matched_question": "Total by segment?",
        "content": "old prose",
        "meta": {
            "plan_steps": ["group by segment"],
            "explorer_code": "result = df.groupby('segment').sum()",
            "filters_used": ["segment"],
            "query_result": {
                "code": "result = 1",
                "result": {"type": "scalar", "value": 1},
            },
            "used_documents": [{"filename": "sales.csv"}],
        },
    }
    seed = build_reuse_seed_state(_ctx(), prior)
    assert seed is not None
    assert seed["query_result"]["result"]["value"] == 1
    assert seed["explorer_code"].startswith("result =")
    assert seed["reuse_evidence"] is True
    assert seed["error"] == ""
    assert seed["hitl_approved"] is True


def test_seed_rejects_failed_meta() -> None:
    prior = {
        "matched_question": "Total by segment?",
        "content": "could not complete",
        "meta": {
            "analysis_failed": True,
            "query_result": {
                "code": "x",
                "result": {"type": "scalar", "value": 1},
            },
        },
    }
    assert build_reuse_seed_state(_ctx(), prior) is None


def test_seed_rejects_empty_query_result() -> None:
    prior = {
        "matched_question": "Total by segment?",
        "content": "something",
        "meta": {"query_result": {"code": "x", "result": {}}},
    }
    assert build_reuse_seed_state(_ctx(), prior) is None


def test_find_reusable_skips_reused_flag() -> None:
    import asyncio
    from uuid import uuid4

    from app.analysis import memory as memory_mod

    question = "Total by segment?"
    rows = [
        SimpleNamespace(role="user", content=question, meta={}),
        SimpleNamespace(
            role="assistant",
            content="Enterprise 100",
            meta={
                "reused": True,
                "query_result": {
                    "code": "x",
                    "result": {"type": "scalar", "value": 1},
                },
            },
        ),
        SimpleNamespace(role="user", content=question, meta={}),
    ]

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

    found = asyncio.run(
        memory_mod.find_reusable_answer(
            _FakeSession(rows), conversation_id=uuid4(), question=question
        )
    )
    assert found is None
