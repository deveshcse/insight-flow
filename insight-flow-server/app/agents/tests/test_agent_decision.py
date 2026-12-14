"""Agent must not finish data questions without explore output."""

from __future__ import annotations

from app.agents.agent_decision import (
    _normalize_agent_action,
    agent_node,
    has_usable_query_result,
)


def test_has_usable_query_result() -> None:
    assert has_usable_query_result({}) is False
    assert has_usable_query_result({"query_result": {}}) is False
    assert (
        has_usable_query_result({"query_result": {"code": "x", "result": {}}})
        is False
    )
    assert (
        has_usable_query_result(
            {
                "query_result": {
                    "code": "x",
                    "result": {"type": "scalar", "value": 1},
                }
            }
        )
        is True
    )


def test_normalize_blocks_premature_done() -> None:
    assert (
        _normalize_agent_action(
            "done",
            has_plan=True,
            has_result=False,
            has_error=False,
            critic_hint="",
            round_n=0,
        )
        == "pandas_explore"
    )
    assert (
        _normalize_agent_action(
            "done",
            has_plan=False,
            has_result=False,
            has_error=False,
            critic_hint="",
            round_n=1,
        )
        == "plan_analysis"
    )
    assert (
        _normalize_agent_action(
            "done",
            has_plan=True,
            has_result=True,
            has_error=False,
            critic_hint="",
            round_n=2,
        )
        == "done"
    )


def test_agent_node_forces_explore_when_llm_says_done(monkeypatch) -> None:
    class _FakeDecision:
        action = "done"
        reason = "skip"

    class _FakeStructured:
        def invoke(self, _messages):
            return _FakeDecision()

    class _FakeLlm:
        def with_structured_output(self, _schema):
            return _FakeStructured()

    monkeypatch.setattr(
        "app.agents.agent_decision.get_chat_model", lambda **_kwargs: _FakeLlm()
    )
    out = agent_node(
        {
            "question": "Total cost by segment?",
            "frames": [],
            "plan_steps": ["group by segment"],
            "agent_round": 0,
        }
    )
    assert out["agent_action"] == "pandas_explore"
