"""LLM-callable PDF tools (LangChain @tool) bound to one user's chunk corpus."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import BaseTool, tool

from app.connectors.pandas_explorer import PandasExplorerError, execute_pandas_code
from app.documents.pdf_rag.corpus import PdfCorpus
from app.documents.pdf_rag.date_ranges import (
    calculate_date_ranges as compute_date_ranges,
)
from app.documents.pdf_rag.table_parse import table_to_dataframe

MAX_TOOL_OUTPUT_CHARS = 6_000
MAX_CHUNK_CHARS_IN_LIST = 1_200
MAX_TABLES_PER_COMPUTE = 5


def _truncate(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _chunk_label(corpus: PdfCorpus, chunk: dict[str, Any]) -> str:
    filename = corpus.filename_by_id.get(chunk["document_id"], "document.pdf")
    parts = [f"[{chunk['id']}]", filename, f"p.{chunk['page_number']}"]
    if chunk.get("heading_path"):
        parts.append(f"Section: {chunk['heading_path']}")
    parts.append(chunk.get("chunk_type") or "text")
    return " · ".join(parts)


def _format_chunks(corpus: PdfCorpus, chunks: list[dict[str, Any]]) -> str:
    blocks = [
        f"{_chunk_label(corpus, c)}\n{_truncate(c['content'], MAX_CHUNK_CHARS_IN_LIST)}"
        for c in chunks
    ]
    return _truncate("\n\n---\n\n".join(blocks), MAX_TOOL_OUTPUT_CHARS)


def _resolve_document_id(corpus: PdfCorpus, filename: str) -> str | None:
    """Map a filename to a document id; blank filename works only for one document."""
    wanted = filename.strip().casefold()
    if not wanted:
        ids = list(corpus.filename_by_id)
        return ids[0] if len(ids) == 1 else None
    for document_id, name in corpus.filename_by_id.items():
        if name.casefold() == wanted:
            return document_id
    return None


def build_pdf_tools(corpus: PdfCorpus) -> list[BaseTool]:
    """Create the tool set. Each tool reads the in-memory corpus only."""

    @tool
    def search_document_chunks(query: str, top_k: int = 5) -> str:
        """Semantic search over the attached PDFs. Returns the best excerpts with chunk id, file, page, section, and type."""
        hits = corpus.search(query, top_k=min(max(1, int(top_k)), 10))
        return _format_chunks(corpus, hits) or "No matching excerpts."

    @tool
    def get_page_text(filename: str, page_number: int) -> str:
        """Return all extracted text for one page of an attached PDF. Leave filename blank if only one PDF is attached."""
        document_id = _resolve_document_id(corpus, filename)
        if document_id is None:
            return f"Unknown or ambiguous file '{filename}'. Attached: {', '.join(corpus.filename_by_id.values())}"
        page_chunks = [
            c
            for c in corpus.chunks
            if c["document_id"] == document_id and c["page_number"] == int(page_number)
        ]
        if not page_chunks:
            return f"No text stored for page {page_number}."
        corpus.touch(page_chunks)
        return _format_chunks(corpus, page_chunks)

    @tool
    def get_section_text(section: str, filename: str = "") -> str:
        """Return the text under a section heading (matched case-insensitively against heading paths, e.g. 'Revenue')."""
        needle = section.strip().casefold()
        document_id = _resolve_document_id(corpus, filename) if filename.strip() else None
        matches = [
            c
            for c in corpus.chunks
            if needle and needle in str(c.get("heading_path") or "").casefold()
            and (document_id is None or c["document_id"] == document_id)
        ]
        if not matches:
            return f"No section matching '{section}'."
        matches = matches[:12]
        corpus.touch(matches)
        return _format_chunks(corpus, matches)

    @tool
    def list_table_chunks(filename: str = "") -> str:
        """List table chunks (id, file, page, section, header row) so you can pick one for read_table or compute_over_tables."""
        document_id = _resolve_document_id(corpus, filename) if filename.strip() else None
        tables = [
            c
            for c in corpus.chunks
            if c.get("chunk_type") == "table"
            and (document_id is None or c["document_id"] == document_id)
        ]
        if not tables:
            return "No table chunks found."
        lines = []
        for chunk in tables:
            header = chunk["content"].splitlines()[0] if chunk["content"] else ""
            lines.append(f"{_chunk_label(corpus, chunk)} · header: {header}")
        return _truncate("\n".join(lines), MAX_TOOL_OUTPUT_CHARS)

    @tool
    def read_table(chunk_id: str) -> str:
        """Return one table chunk as Markdown so you can read its rows exactly."""
        chunk = corpus.chunk_by_id(chunk_id.strip())
        if chunk is None:
            return f"Unknown chunk id '{chunk_id}'."
        if chunk.get("chunk_type") != "table":
            return f"Chunk {chunk_id} is not a table. Use get_page_text or get_section_text."
        corpus.touch([chunk])
        return _format_chunks(corpus, [chunk])

    @tool
    def compute_over_tables(chunk_ids: list[str], pandas_code: str) -> str:
        """Run pandas code on table chunks to compute totals, differences, ratios, filters, rankings, or comparisons. Tables are DataFrames table_1, table_2, ... (also df = table_1). Numeric columns are parsed to numbers. Assign the final answer to `result`."""
        ids = [str(i).strip() for i in chunk_ids][:MAX_TABLES_PER_COMPUTE]
        chunks = [corpus.chunk_by_id(i) for i in ids]
        if not chunks or any(c is None for c in chunks):
            return "Unknown chunk id in chunk_ids. Call list_table_chunks first."
        try:
            frames = {
                f"table_{index}": table_to_dataframe(chunk["content"])
                for index, chunk in enumerate(chunks, start=1)
            }
            outcome = execute_pandas_code(frames, pandas_code, primary_alias="table_1")
        except (PandasExplorerError, ValueError) as exc:
            return f"Computation error: {exc}. Fix the code and try again."
        corpus.touch([c for c in chunks if c is not None])
        payload = {"result": outcome["result"]}
        if outcome.get("stdout"):
            payload["stdout"] = outcome["stdout"]
        return _truncate(json.dumps(payload, default=str, ensure_ascii=False), MAX_TOOL_OUTPUT_CHARS)

    @tool
    def calculate_date_ranges(
        ranges: list[dict[str, Any]],
        exclude_categories: list[str] | None = None,
    ) -> str:
        """Deterministically compute per-item durations, merged total duration (overlaps merged), per-category totals, and optional filtered totals for any date ranges (work history, contracts, leases, project phases, etc.). Each item has keys: label, start, end_or_present (use 'Present' for ongoing), and optional category. Never do date math in your head."""
        try:
            summary = compute_date_ranges(
                ranges, exclude_categories=exclude_categories
            )
        except (ValueError, TypeError) as exc:
            return f"Date range error: {exc}"
        return _truncate(
            json.dumps(summary, default=str, ensure_ascii=False),
            MAX_TOOL_OUTPUT_CHARS,
        )

    return [
        search_document_chunks,
        get_page_text,
        get_section_text,
        list_table_chunks,
        read_table,
        compute_over_tables,
        calculate_date_ranges,
    ]
