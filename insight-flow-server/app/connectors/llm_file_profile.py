"""LLM full-file structural profile via markdown Documents (no heuristic detectors)."""

from __future__ import annotations

import csv
import io
import json
import logging
import re
import time
from typing import Any, Literal

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# Free-tier GenerateContent input TPM is 250K; leave headroom for system/output.
_FREE_TIER_TPM_BUDGET = 180_000
_RATE_LIMIT_RETRIES = 4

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


def _prompt_char_len(envelope: dict[str, Any], parts: list[dict[str, Any]]) -> int:
    return len(json.dumps({**envelope, "parts": parts}, default=str))


def part_row_span(part: dict[str, Any]) -> dict[str, int] | None:
    meta = part.get("metadata") or {}
    start = int(meta.get("row_start", 0))
    end = int(meta.get("row_end", start))
    if end > start:
        return {"start": start, "end": end}
    return None


def batch_default_usable(parts: list[dict[str, Any]]) -> list[dict[str, int]]:
    spans = [s for p in parts if (s := part_row_span(p))]
    return merge_ranges(spans)


def pack_parts_into_batches(
    parts: list[dict[str, Any]],
    *,
    envelope: dict[str, Any],
    max_chars: int,
) -> list[list[dict[str, Any]]]:
    """Pack consecutive markdown parts into prompt-sized batches (in order)."""
    if not parts:
        return []
    budget = max(10_000, int(max_chars))
    batches: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for part in parts:
        candidate = current + [part]
        if current and _prompt_char_len(envelope, candidate) > budget:
            batches.append(current)
            current = [part]
            continue
        current = candidate
    if current:
        batches.append(current)
    return batches


def merge_ranges(ranges: list[dict[str, int]]) -> list[dict[str, int]]:
    """Merge overlapping / adjacent half-open ranges."""
    if not ranges:
        return []
    ordered = sorted(
        (
            {"start": int(r["start"]), "end": int(r["end"])}
            for r in ranges
            if int(r["end"]) > int(r["start"])
        ),
        key=lambda r: (r["start"], r["end"]),
    )
    if not ordered:
        return []
    out = [dict(ordered[0])]
    for r in ordered[1:]:
        last = out[-1]
        if r["start"] <= last["end"]:
            last["end"] = max(last["end"], r["end"])
        else:
            out.append(dict(r))
    return out


def subtract_ranges(
    base: list[dict[str, int]], remove: list[dict[str, int]]
) -> list[dict[str, int]]:
    """Return base ranges with remove ranges punched out."""
    if not base:
        return []
    if not remove:
        return merge_ranges(base)
    result = merge_ranges(base)
    for cut in merge_ranges(remove):
        next_result: list[dict[str, int]] = []
        for span in result:
            if cut["end"] <= span["start"] or cut["start"] >= span["end"]:
                next_result.append(span)
                continue
            if span["start"] < cut["start"]:
                next_result.append({"start": span["start"], "end": cut["start"]})
            if cut["end"] < span["end"]:
                next_result.append({"start": cut["end"], "end": span["end"]})
        result = next_result
    return result


def merge_chunk_verdicts(
    chunk_verdicts: list[dict[str, Any]], *, total_rows: int
) -> dict[str, Any]:
    """Combine per-batch verdicts into one file-level verdict."""
    usable: list[dict[str, int]] = []
    ignored: list[dict[str, int]] = []
    findings: list[str] = []
    assumptions: list[str] = []
    handling_bits: list[str] = []
    needs_confirm = False

    for idx, verdict in enumerate(chunk_verdicts, start=1):
        usable.extend(verdict.get("usable_row_ranges") or [])
        ignored.extend(verdict.get("ignored_row_ranges") or [])
        findings.extend(verdict.get("findings") or [])
        assumptions.extend(verdict.get("assumptions") or [])
        needs_confirm = needs_confirm or bool(verdict.get("needs_user_confirm"))
        note = (verdict.get("data_handling") or "").strip()
        if note:
            handling_bits.append(f"batch {idx}/{len(chunk_verdicts)}: {note}")

    usable = merge_ranges(usable)
    ignored = merge_ranges(ignored)
    # Prefer ignore over use when a row appears in both.
    usable = subtract_ranges(usable, ignored)

    usable_rows = sum(r["end"] - r["start"] for r in usable)
    if usable_rows <= 0:
        status: AnalysisStatus = "blocked"
        usable = []
    elif usable_rows >= total_rows and not ignored:
        status = "ready"
        usable = [{"start": 0, "end": total_rows}] if total_rows else []
    elif any(v.get("analysis_status") == "partial" for v in chunk_verdicts) or ignored:
        status = "partial"
    elif usable_rows < total_rows:
        status = "partial"
    else:
        status = "ready"

    # Dedupe findings / assumptions while preserving order.
    def _uniq(items: list[str]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for item in items:
            text = str(item).strip()
            if not text or text in seen:
                continue
            seen.add(text)
            out.append(text)
        return out

    findings = _uniq(findings)
    assumptions = _uniq(assumptions)
    assumptions.append(
        f"STEP 0 scanned {len(chunk_verdicts)} sequential batch(es) covering the full file."
    )

    if handling_bits:
        data_handling = "Data handling: " + " | ".join(handling_bits)
    else:
        data_handling = (
            f"Data handling: status={status}; usable={usable}; ignored={ignored}."
        )

    return {
        "analysis_status": status,
        "usable_row_ranges": usable,
        "ignored_row_ranges": ignored,
        "findings": findings,
        "data_handling": data_handling,
        "needs_user_confirm": needs_confirm,
        "assumptions": assumptions,
        "rows_before": total_rows,
        "rows_after": sum(r["end"] - r["start"] for r in usable),
        "profile_batches": len(chunk_verdicts),
    }


def _normalize_verdict(
    raw: FileProfileVerdictModel,
    *,
    total_rows: int,
    default_usable: list[dict[str, int]] | None = None,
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
        usable = list(default_usable) if default_usable else [{"start": 0, "end": total_rows}]
    if status in {"ready", "partial"} and not usable:
        status = "blocked"
    if status == "blocked":
        # For a batch, blocked means none of this batch's rows are usable.
        if default_usable:
            ignored = merge_ranges([*ignored, *default_usable])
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


_CACHEABLE_VERDICT_KEYS = (
    "analysis_status",
    "usable_row_ranges",
    "ignored_row_ranges",
    "findings",
    "data_handling",
    "needs_user_confirm",
    "assumptions",
    "rows_before",
    "rows_after",
    "document_parts",
    "parts_sent",
    "profile_batches",
    "parts_sampled",
    "rules",
    "signal_kinds",
)


def cacheable_file_profile(verdict: dict[str, Any]) -> dict[str, Any]:
    """Compact STEP 0 verdict safe to persist on ``documents.profile``."""
    out: dict[str, Any] = {}
    for key in _CACHEABLE_VERDICT_KEYS:
        if key in verdict:
            out[key] = verdict[key]
    status = str(out.get("analysis_status") or "").strip()
    if status not in {"ready", "partial", "blocked"}:
        out["analysis_status"] = "blocked"
    return out


def is_stale_full_file_llm_failure(verdict: dict[str, Any] | None) -> bool:
    """True for old full-file batch-LLM failures that should not be reused."""
    if not isinstance(verdict, dict):
        return False
    blob = " ".join(
        [
            str(verdict.get("data_handling") or ""),
            " ".join(str(f) for f in (verdict.get("findings") or [])),
        ]
    ).lower()
    return (
        "file profile llm call failed on batch" in blob
        or ("batch " in blob and "/76" in blob)
        or ("failing closed" in blob and "resource_exhausted" in blob)
        or ("failing closed" in blob and "402" in blob)
        or ("failing closed" in blob and "prompt tokens limit exceeded" in blob)
    )


def cached_file_profile_from_document_profile(
    profile: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Return a reusable STEP 0 verdict from a saved document profile, if any."""
    if not isinstance(profile, dict):
        return None
    nested = profile.get("file_profile")
    if not isinstance(nested, dict):
        return None
    status = str(nested.get("analysis_status") or "").strip()
    if status not in {"ready", "partial", "blocked"}:
        return None
    # Discard blocked caches left by the retired full-file batch LLM path.
    if is_stale_full_file_llm_failure(nested):
        return None
    return cacheable_file_profile(nested)


def estimate_prompt_tokens(payload: str) -> int:
    """Rough token estimate (chars/4) for free-tier TPM pacing."""
    return max(1, len(payload) // 4)


def is_rate_limit_error(exc: BaseException) -> bool:
    text = str(exc).upper()
    return (
        "429" in text
        or "RESOURCE_EXHAUSTED" in text
        or "RATE_LIMIT" in text
        or "QUOTA EXCEEDED" in text
        # OpenRouter credit / per-request prompt budget (often 402).
        or "PROMPT TOKENS LIMIT EXCEEDED" in text
    )


def is_prompt_budget_error(exc: BaseException) -> bool:
    text = str(exc).upper()
    return "PROMPT TOKENS LIMIT EXCEEDED" in text or (
        "402" in text and "PROMPT" in text
    )


def rate_limit_retry_seconds(exc: BaseException, *, default: float = 15.0) -> float:
    """Parse provider retry hint; add a small buffer."""
    text = str(exc)
    match = re.search(r"retry in\s+([0-9]+(?:\.[0-9]+)?)\s*s", text, re.I)
    if match:
        return max(1.0, float(match.group(1)) + 1.5)
    match = re.search(r"'retryDelay':\s*'([0-9]+)s'", text)
    if match:
        return max(1.0, float(match.group(1)) + 1.5)
    return default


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

    parts_payload = [
        {"metadata": doc.metadata, "markdown": doc.page_content} for doc in docs
    ]
    envelope = {
        "filename": filename,
        "header": header,
        "total_data_rows": total_rows,
        "column_count": len(header),
        "document_parts": len(docs),
        "instruction": "",
    }
    batches = pack_parts_into_batches(
        parts_payload,
        envelope=envelope,
        max_chars=settings.file_profile_max_prompt_chars,
    )
    chunk_verdicts: list[dict[str, Any]] = []
    window_tokens = 0
    window_started = time.monotonic()

    for batch_i, batch_parts in enumerate(batches, start=1):
        default_usable = batch_default_usable(batch_parts)
        span_note = ", ".join(
            f"[{r['start']}, {r['end']})" for r in default_usable
        ) or "[empty]"
        instruction = (
            f"This is batch {batch_i}/{len(batches)} of a sequential full-file scan. "
            f"Only judge the rows in these parts (spans {span_note}). "
            "Cite 0-based half-open data-row ranges inside those spans. "
            "Do not guess remaps without a real header row in the block. "
            "If this batch looks clean, analysis_status=ready and usable_row_ranges "
            "may cover the batch spans; if only some rows are good, use partial; "
            "if none are trustworthy, use blocked."
        )
        human = {
            **envelope,
            "instruction": instruction,
            "batch_index": batch_i,
            "batch_count": len(batches),
            "parts_sent": len(batch_parts),
            "parts": batch_parts,
        }
        human_payload = json.dumps(human, default=str)
        est_tokens = estimate_prompt_tokens(human_payload)

        # Pace under free-tier input TPM so rapid batches don't 429.
        elapsed = time.monotonic() - window_started
        if elapsed >= 60:
            window_tokens = 0
            window_started = time.monotonic()
            elapsed = 0.0
        if window_tokens + est_tokens > _FREE_TIER_TPM_BUDGET:
            sleep_for = max(1.0, 60.0 - elapsed + 1.0)
            logger.info(
                "STEP 0 pacing before batch %s/%s: sleep %.1fs (window_tokens=%s)",
                batch_i,
                len(batches),
                sleep_for,
                window_tokens,
            )
            time.sleep(sleep_for)
            window_tokens = 0
            window_started = time.monotonic()

        result: FileProfileVerdictModel | None = None
        last_exc: BaseException | None = None
        for attempt in range(1, _RATE_LIMIT_RETRIES + 1):
            try:
                result = structured.invoke(
                    [
                        SystemMessage(content=FILE_PROFILE_SYSTEM),
                        HumanMessage(content=human_payload),
                    ]
                )
                last_exc = None
                break
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if not is_rate_limit_error(exc) or attempt >= _RATE_LIMIT_RETRIES:
                    break
                delay = rate_limit_retry_seconds(exc)
                logger.warning(
                    "STEP 0 rate limit on batch %s/%s attempt %s/%s; retry in %.1fs",
                    batch_i,
                    len(batches),
                    attempt,
                    _RATE_LIMIT_RETRIES,
                    delay,
                )
                time.sleep(delay)
                window_tokens = 0
                window_started = time.monotonic()

        if result is None:
            verdict = _blocked_verdict(
                f"File profile LLM call failed on batch {batch_i}/{len(batches)} "
                f"({last_exc}). Failing closed — no analysis."
            )
            verdict["header"] = header
            verdict["document_parts"] = len(docs)
            verdict["parts_sent"] = sum(len(b) for b in batches[:batch_i])
            verdict["profile_batches"] = batch_i
            return verdict

        window_tokens += est_tokens
        chunk_verdicts.append(
            _normalize_verdict(
                result,
                total_rows=total_rows,
                default_usable=default_usable,
            )
        )

    verdict = merge_chunk_verdicts(chunk_verdicts, total_rows=total_rows)
    verdict["header"] = header
    verdict["document_parts"] = len(docs)
    verdict["parts_sent"] = len(parts_payload)
    verdict["parts_sampled"] = False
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
