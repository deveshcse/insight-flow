"""PDF @tool functions over an in-memory corpus (fixture chunks, fake embeddings)."""

from __future__ import annotations

from app.documents.pdf_rag.corpus import build_pdf_corpus
from app.documents.pdf_rag.tools import build_pdf_tools

DOC_ID = "doc-1"
TABLE_TEXT = (
    "| Quarter | Revenue | Cost |\n"
    "| --- | ---: | ---: |\n"
    "| Q1 | 1000 | 800 |\n"
    "| Q2 | 900 | 950 |\n"
)


def _fake_embed(text: str) -> list[float]:
    lowered = text.lower()
    return [
        1.0 if "profit" in lowered or "cost" in lowered else 0.0,
        1.0 if "revenue" in lowered else 0.0,
        0.1,
    ]


def _corpus():
    chunks = [
        {
            "id": "c-table",
            "document_id": DOC_ID,
            "page_number": 3,
            "content": TABLE_TEXT.strip(),
            "heading_path": "Financials > Quarterly",
            "chunk_type": "table",
            "chunk_index": 0,
            "embedding": [1.0, 0.0, 0.1],
        },
        {
            "id": "c-text",
            "document_id": DOC_ID,
            "page_number": 1,
            "content": "Revenue grew in the first half of the year.",
            "heading_path": "Financials",
            "chunk_type": "text",
            "chunk_index": 1,
            "embedding": [0.0, 1.0, 0.1],
        },
    ]
    return build_pdf_corpus(
        chunks,
        filename_by_id={DOC_ID: "report.pdf"},
        embed_query=_fake_embed,
    )


def _tools_by_name(corpus):
    return {tool.name: tool for tool in build_pdf_tools(corpus)}


def test_search_ranks_by_similarity_and_marks_chunks_used() -> None:
    corpus = _corpus()
    tools = _tools_by_name(corpus)

    output = tools["search_document_chunks"].invoke({"query": "profit cost", "top_k": 1})

    assert "[c-table]" in output
    assert "report.pdf · p.3" in output
    assert [c["id"] for c in corpus.touched_chunks()] == ["c-table"]


def test_get_page_text_resolves_single_document_without_filename() -> None:
    corpus = _corpus()
    tools = _tools_by_name(corpus)

    output = tools["get_page_text"].invoke({"filename": "", "page_number": 1})

    assert "first half of the year" in output


def test_get_section_text_matches_heading_path() -> None:
    corpus = _corpus()
    tools = _tools_by_name(corpus)

    output = tools["get_section_text"].invoke({"section": "quarterly"})

    assert "[c-table]" in output
    assert "[c-text]" not in output


def test_list_and_read_table_return_markdown() -> None:
    corpus = _corpus()
    tools = _tools_by_name(corpus)

    listing = tools["list_table_chunks"].invoke({"filename": "report.pdf"})
    assert "[c-table]" in listing
    assert "header: | Quarter | Revenue | Cost |" in listing

    table = tools["read_table"].invoke({"chunk_id": "c-table"})
    assert "| Q2 | 900 | 950 |" in table


def test_compute_over_tables_runs_pandas_logic_on_parsed_numbers() -> None:
    corpus = _corpus()
    tools = _tools_by_name(corpus)

    output = tools["compute_over_tables"].invoke(
        {
            "chunk_ids": ["c-table"],
            "pandas_code": "result = (table_1['Revenue'] - table_1['Cost']).tolist()",
        }
    )

    assert "200.0" in output
    assert "-50.0" in output


def test_compute_over_tables_reports_errors_instead_of_raising() -> None:
    corpus = _corpus()
    tools = _tools_by_name(corpus)

    output = tools["compute_over_tables"].invoke(
        {"chunk_ids": ["c-table"], "pandas_code": "import os\nresult = 1"}
    )

    assert output.startswith("Computation error")
