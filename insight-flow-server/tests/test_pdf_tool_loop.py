"""PDF tool loop with a scripted fake chat model (no network)."""

from __future__ import annotations

from langchain_core.messages import AIMessageChunk, ToolMessage

from app.documents.pdf_rag import tool_loop
from app.documents.pdf_rag.corpus import build_pdf_corpus
from app.documents.pdf_rag.tools import build_pdf_tools


class ScriptedChatModel:
    """Returns one scripted list of chunks per stream() call."""

    def __init__(self, scripted_rounds: list[list[AIMessageChunk]]) -> None:
        self._rounds = list(scripted_rounds)
        self.seen_messages: list[list] = []
        self.bound = False

    def bind_tools(self, tools):
        self.bound = True
        return self

    def stream(self, messages):
        self.seen_messages.append(list(messages))
        yield from self._rounds.pop(0)


def _corpus():
    chunks = [
        {
            "id": "c-table",
            "document_id": "doc-1",
            "page_number": 2,
            "content": "| Quarter | Revenue | Cost |\n| --- | ---: | ---: |\n| Q1 | 1000 | 800 |",
            "heading_path": None,
            "chunk_type": "table",
            "chunk_index": 0,
            "embedding": [1.0, 0.0],
        }
    ]
    return build_pdf_corpus(
        chunks,
        filename_by_id={"doc-1": "report.pdf"},
        embed_query=lambda _text: [1.0, 0.0],
    )


def _hits(corpus):
    return corpus.search("revenue", top_k=1)


def test_loop_runs_tool_then_streams_final_answer(monkeypatch) -> None:
    corpus = _corpus()
    compute_call = {
        "name": "compute_over_tables",
        "args": {
            "chunk_ids": ["c-table"],
            "pandas_code": "result = (table_1['Revenue'] - table_1['Cost']).tolist()",
        },
        "id": "call-1",
    }
    fake = ScriptedChatModel(
        [
            [AIMessageChunk(content="", tool_calls=[compute_call])],
            [AIMessageChunk(content="Profit is 200 in Q1 "), AIMessageChunk(content="[p.2].")],
        ]
    )
    monkeypatch.setattr(tool_loop, "get_chat_model", lambda **_kwargs: fake)

    events = list(
        tool_loop.iter_pdf_tool_answer(
            question="Was Q1 profitable?",
            hits=_hits(corpus),
            corpus=corpus,
            tools=build_pdf_tools(corpus),
            max_rounds=3,
        )
    )

    assert fake.bound is True
    assert [e for e in events if e.kind == "tool"] == [
        tool_loop.PdfAnswerEvent("tool", "compute_over_tables")
    ]
    answer = "".join(e.value for e in events if e.kind == "token")
    assert answer == "Profit is 200 in Q1 [p.2]."

    second_round_messages = fake.seen_messages[1]
    tool_messages = [m for m in second_round_messages if isinstance(m, ToolMessage)]
    assert len(tool_messages) == 1
    assert "200.0" in tool_messages[0].content


def test_loop_forces_final_answer_after_max_rounds(monkeypatch) -> None:
    corpus = _corpus()
    looping_call = {"name": "list_table_chunks", "args": {"filename": ""}, "id": "x"}
    fake = ScriptedChatModel(
        [
            [AIMessageChunk(content="", tool_calls=[looping_call])],
            [AIMessageChunk(content="Partial answer without more tools.")],
        ]
    )
    monkeypatch.setattr(tool_loop, "get_chat_model", lambda **_kwargs: fake)

    events = list(
        tool_loop.iter_pdf_tool_answer(
            question="q",
            hits=_hits(corpus),
            corpus=corpus,
            tools=build_pdf_tools(corpus),
            max_rounds=1,
        )
    )

    answer = "".join(e.value for e in events if e.kind == "token")
    assert answer == "Partial answer without more tools."
    assert len(fake.seen_messages) == 2


def test_fallback_to_single_shot_when_tools_unsupported(monkeypatch) -> None:
    corpus = _corpus()

    class NoToolsModel:
        def bind_tools(self, tools):
            raise NotImplementedError("tool calling not supported")

    monkeypatch.setattr(tool_loop, "get_chat_model", lambda **_kwargs: NoToolsModel())
    monkeypatch.setattr(
        tool_loop,
        "iter_pdf_rag_answer",
        lambda **_kwargs: iter(["Single-shot answer."]),
    )

    events = list(
        tool_loop.iter_pdf_answer_events(
            question="q",
            hits=_hits(corpus),
            corpus=corpus,
            tools=build_pdf_tools(corpus),
            max_rounds=2,
        )
    )

    assert [e.value for e in events] == ["Single-shot answer."]
