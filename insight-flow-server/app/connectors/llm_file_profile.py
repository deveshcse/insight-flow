"""LLM full-file structural profile via markdown Documents (no heuristic detectors)."""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Literal

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.core.config import get_settings

AnalysisStatus = Literal["ready", "partial", "blocked"]


class RowRangeModel(BaseModel):
    """0-based half-open range over data rows (header is not counted)."""

    start: int = Field(ge=0)
    end: int = Field(ge=0)


class FileProfileVerdictModel(BaseModel):
    analysis_status: AnalysisStatus = Field(
        description="ready = whole usable; partial = some ranges only; blocked = do not analyze"
    )
    usable_row_ranges: list[RowRangeModel] = Field(default_factory=list)
    ignored_row_ranges: list[RowRangeModel] = Field(default_factory=list)
    findings: list[str] = Field(
        default_factory=list,
        description="Structural issues seen (stacked tables, shifts, totals, etc.)",
    )
    data_handling: str = Field(
        description=(
            "Short note: which row ranges used/ignored and why; assumptions; "
            "ask user to confirm when ambiguous"
        )
    )
    needs_user_confirm: bool = False
    assumptions: list[str] = Field(default_factory=list)


def load_csv_as_text_table(content: bytes) -> tuple[list[str], list[list[str]]]:
    """Parse CSV bytes as text only — no type coercion."""
    if not content:
        raise ValueError("CSV content is empty")
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    rows = [[cell if cell is not None else "" for cell in row] for row in reader]
    if not rows:
        raise ValueError("CSV has no rows")
    header = [str(c).strip() or f"col_{i}" for i, c in enumerate(rows[0])]
    width = len(header)
    data: list[list[str]] = []
    for row in rows[1:]:
        padded = list(row) + [""] * max(0, width - len(row))
        data.append([str(c) for c in padded[:width]])
    return header, data


def table_to_markdown(header: list[str], data: list[list[str]]) -> str:
    """Render the full table as GitHub-style markdown (every data row)."""
    def _esc(cell: str) -> str:
        return str(cell).replace("|", "\\|").replace("\n", " ").strip()

    lines = [
        "| " + " | ".join(_esc(h) for h in header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    for row in data:
        lines.append("| " + " | ".join(_esc(c) for c in row) + " |")
    return "\n".join(lines)


def markdown_documents_from_table(
    header: list[str],
    data: list[list[str]],
    *,
    filename: str = "upload.csv",
    rows_per_chunk: int | None = None,
) -> list[Document]:
    """Full file as LangChain Documents (markdown). Chunk by rows when large."""
    settings = get_settings()
    if rows_per_chunk is not None:
        chunk_rows = max(1, int(rows_per_chunk))
    else:
        chunk_rows = max(20, int(settings.file_profile_rows_per_chunk))
    total = len(data)
    if total == 0:
        md = table_to_markdown(header, [])
        return [
            Document(
                page_content=md,
                metadata={
                    "filename": filename,
                    "part": 1,
                    "parts": 1,
                    "row_start": 0,
                    "row_end": 0,
                    "total_rows": 0,
                    "column_count": len(header),
                    "format": "markdown_table",
                },
            )
        ]

    docs: list[Document] = []
    starts = list(range(0, total, chunk_rows))
    parts = len(starts)
    for part_i, start in enumerate(starts, start=1):
        end = min(start + chunk_rows, total)
        chunk_md = table_to_markdown(header, data[start:end])
        preface = (
            f"# CSV file: {filename}\n\n"
            f"Part {part_i}/{parts} · data rows [{start}, {end}) of {total} "
            f"· columns={len(header)}\n\n"
            "Row indices below are absolute 0-based data-row indices "
            "(header not included).\n\n"
        )
        # Annotate each markdown body row with absolute index in an HTML comment
        # so the model can cite ranges without relying on pandas heuristics.
        annotated_lines = chunk_md.splitlines()
        body_lines = annotated_lines[:2]  # header + separator
        for offset, line in enumerate(annotated_lines[2:]):
            abs_i = start + offset
            body_lines.append(f"<!-- row:{abs_i} --> {line}")
        docs.append(
            Document(
                page_content=preface + "\n".join(body_lines),
                metadata={
                    "filename": filename,
                    "part": part_i,
                    "parts": parts,
                    "row_start": start,
                    "row_end": end,
                    "total_rows": total,
                    "column_count": len(header),
                    "format": "markdown_table",
                },
            )
        )
    return docs


def _blocked_verdict(reason: str) -> dict[str, Any]:
    return {
        "analysis_status": "blocked",
        "usable_row_ranges": [],
        "ignored_row_ranges": [],
        "findings": [reason],
        "data_handling": (
            "Data handling: analysis blocked. "
            f"{reason} No aggregations were run."
        ),
        "needs_user_confirm": True,
        "assumptions": [],
    }


def _normalize_verdict(
    raw: FileProfileVerdictModel, *, total_rows: int
) -> dict[str, Any]:
    def _clamp_ranges(ranges: list[RowRangeModel]) -> list[dict[str, int]]:
        out: list[dict[str, int]] = []
        for r in ranges:
            start = max(0, min(int(r.start), total_rows))
            end = max(start, min(int(r.end), total_rows))
            if end > start:
                out.append({"start": start, "end": end})
        return out

    usable = _clamp_ranges(raw.usable_row_ranges)
    ignored = _clamp_ranges(raw.ignored_row_ranges)
    status: AnalysisStatus = raw.analysis_status
    if status == "ready" and not usable and total_rows > 0:
        usable = [{"start": 0, "end": total_rows}]
    if status in {"ready", "partial"} and not usable:
        status = "blocked"
    if status == "blocked":
        usable = []

    data_handling = (raw.data_handling or "").strip()
    if not data_handling:
        data_handling = (
            f"Data handling: status={status}; "
            f"usable={usable}; ignored={ignored}."
        )
    if not data_handling.lower().startswith("data handling"):
        data_handling = f"Data handling: {data_handling}"

    return {
        "analysis_status": status,
        "usable_row_ranges": usable,
        "ignored_row_ranges": ignored,
        "findings": [str(f) for f in (raw.findings or []) if str(f).strip()],
        "data_handling": data_handling,
        "needs_user_confirm": bool(raw.needs_user_confirm),
        "assumptions": [str(a) for a in (raw.assumptions or []) if str(a).strip()],
        "rows_before": total_rows,
        "rows_after": sum(r["end"] - r["start"] for r in usable),
    }


def profile_file_with_llm(
    content: bytes,
    *,
    filename: str = "upload.csv",
    use_llm: bool | None = None,
) -> dict[str, Any]:
    """Load full CSV as markdown Documents and ask the LLM for a usability verdict."""
    settings = get_settings()
    enabled = settings.file_profile_use_llm if use_llm is None else bool(use_llm)

    try:
        header, data = load_csv_as_text_table(content)
    except Exception as exc:  # noqa: BLE001
        return _blocked_verdict(f"Could not parse CSV as text: {exc}")

    total_rows = len(data)
    docs = markdown_documents_from_table(header, data, filename=filename)

    if not enabled:
        # Tests / offline: treat entire file as ready (no structural LLM call).
        return {
            "analysis_status": "ready",
            "usable_row_ranges": [{"start": 0, "end": total_rows}] if total_rows else [],
            "ignored_row_ranges": [],
            "findings": [],
            "data_handling": (
                "Data handling: LLM file profile skipped; "
                f"using all {total_rows} data row(s)."
            ),
            "needs_user_confirm": False,
            "assumptions": ["file_profile_use_llm=false"],
            "rows_before": total_rows,
            "rows_after": total_rows,
            "header": header,
            "document_parts": len(docs),
        }

    from app.agents.prompts import FILE_PROFILE_SYSTEM
    from app.llm.provider import get_chat_model

    llm = get_chat_model(temperature=0)
    structured = llm.with_structured_output(FileProfileVerdictModel)

    parts_payload = []
    for doc in docs:
        parts_payload.append(
            {
                "metadata": doc.metadata,
                "markdown": doc.page_content,
            }
        )

    human = {
        "filename": filename,
        "header": header,
        "total_data_rows": total_rows,
        "column_count": len(header),
        "document_parts": len(docs),
        "instruction": (
            "The markdown parts cover the ENTIRE file. Decide ready / partial / "
            "blocked. Cite 0-based half-open data-row ranges. Do not guess remaps "
            "without a real header row in the block."
        ),
        "parts": parts_payload,
    }

    try:
        result: FileProfileVerdictModel = structured.invoke(
            [
                SystemMessage(content=FILE_PROFILE_SYSTEM),
                HumanMessage(content=json.dumps(human, default=str)),
            ]
        )
    except Exception as exc:  # noqa: BLE001
        verdict = _blocked_verdict(
            f"File profile LLM call failed ({exc}). Failing closed — no analysis."
        )
        verdict["header"] = header
        verdict["document_parts"] = len(docs)
        return verdict

    verdict = _normalize_verdict(result, total_rows=total_rows)
    verdict["header"] = header
    verdict["document_parts"] = len(docs)
    return verdict


def slice_rows_by_ranges(
    data: list[list[str]], ranges: list[dict[str, int]]
) -> list[list[str]]:
    """Keep only rows covered by usable ranges (deterministic)."""
    if not ranges:
        return []
    keep: list[list[str]] = []
    for r in ranges:
        start = int(r["start"])
        end = int(r["end"])
        keep.extend(data[start:end])
    return keep


def text_table_to_dataframe(
    header: list[str], data: list[list[str]]
):
    """Build a string-typed DataFrame for downstream prep/explorer."""
    import pandas as pd

    frame = pd.DataFrame(data, columns=header, dtype="string")
    return frame.fillna("")
