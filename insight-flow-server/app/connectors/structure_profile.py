"""STEP 0 structure profile: detectors + small LLM sample → rules → full-file apply.

Never sends the whole CSV to an LLM. Scales with file size.
"""

from __future__ import annotations

import json
from typing import Any, Literal

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.connectors.llm_file_profile import (
    cacheable_file_profile,
    load_csv_as_text_table,
    merge_ranges,
    subtract_ranges,
    text_table_to_dataframe,
)
from app.connectors.quality.diagnose import heuristic_diagnose
from app.connectors.quality.detectors import (
    detect_categorical_variants,
    detect_column_role_mismatch,
    detect_duplicate_blocks,
    detect_empty_column_runs,
    detect_empty_row_runs,
    detect_exact_duplicate_rows,
    detect_null_pattern_changes,
    detect_numeric_as_text,
    detect_repeated_header_rows,
    detect_sentinel_values,
    detect_type_signature_changes,
    detect_type_violating_rows,
)
from app.connectors.quality.types import QualityIssue, QualitySignal
from app.core.config import get_settings

AnalysisStatus = Literal["ready", "partial", "blocked"]

# Live STEP 0 detectors (no LLM). Includes duplicates even when slower.
_STRUCTURE_DETECTORS = (
    detect_repeated_header_rows,
    detect_empty_row_runs,
    detect_empty_column_runs,
    detect_null_pattern_changes,
    detect_type_signature_changes,
    detect_column_role_mismatch,
    detect_duplicate_blocks,
    detect_exact_duplicate_rows,
    detect_type_violating_rows,
    detect_numeric_as_text,
    detect_categorical_variants,
    detect_sentinel_values,
)

STRUCTURE_SAMPLE_SYSTEM = """
You review a SMALL sample of a CSV plus detector signals. Infer simple rules for
which rows look like garbage (empty blocks, repeated headers, shifted columns,
SKU appendices). Do NOT invent ranges outside the evidence. Prefer ignore_row_range
rules. If the sample looks clean, return ready with no ignore rules.
""".strip()


class StructureRuleModel(BaseModel):
    kind: Literal["ignore_row_range", "note"] = "ignore_row_range"
    start: int | None = Field(default=None, ge=0)
    end: int | None = Field(default=None, ge=0)
    reason: str = ""


class StructureLLMVerdictModel(BaseModel):
    analysis_status: AnalysisStatus = "partial"
    rules: list[StructureRuleModel] = Field(default_factory=list)
    data_handling: str = ""
    needs_user_confirm: bool = True


def detect_structure_signals(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    if df is None or df.empty:
        return signals
    work = df.copy()
    work.columns = [str(c).strip() for c in work.columns]
    for fn in _STRUCTURE_DETECTORS:
        try:
            signals.extend(fn(work))
        except Exception:  # noqa: BLE001
            continue
    return signals


def _ranges_from_issues(issues: list[QualityIssue]) -> list[dict[str, int]]:
    """Map structural issues to ignored row ranges (conservative)."""
    ignored: list[dict[str, int]] = []
    structural_ops = {
        "drop_rows",
        "split_segments",
        "exclude_duplicate_segment",
    }
    structural_kinds = {
        "repeated_header",
        "repeated_header_rows",
        "stray_block",
        "empty_row_run",
        "possible_duplicate",
        "duplicate_block",
        "exact_duplicate_rows",
        "type_violating_rows",
        "column_shift",
        "type_signature_change",
    }
    for issue in issues:
        kind = str(issue.get("kind") or "")
        signal_kind = str(issue.get("signal_kind") or "")
        proposed = issue.get("proposed_fix") or {}
        op = str(proposed.get("op") or "")
        params = dict(proposed.get("params") or {})
        location = dict(issue.get("location") or {})

        structural_signals = {
            "repeated_header_rows",
            "empty_row_run",
            "empty_column_run",
            "type_signature_change",
            "duplicate_block",
            "exact_duplicate_rows",
            "type_violating_rows",
            "null_pattern_change",
        }
        # Whole-file realign suggestions must not wipe every row.
        if op == "realign_columns":
            rr = params.get("row_range") or location.get("row_range")
            if (
                isinstance(rr, (list, tuple))
                and len(rr) >= 2
                and int(rr[1]) > int(rr[0])
                and int(rr[0]) > 0
            ):
                ignored.append({"start": int(rr[0]), "end": int(rr[1])})
            continue
        is_structural = (
            op in structural_ops
            or kind in structural_kinds
            or signal_kind in structural_signals
            # Conservatively ignore flagged structural windows (null/empty blocks).
            or (op == "flag_rows" and signal_kind in structural_signals)
        )
        if not is_structural:
            continue

        if "row_ranges" in params and isinstance(params["row_ranges"], list):
            for item in params["row_ranges"]:
                if not isinstance(item, (list, tuple)) or len(item) < 2:
                    continue
                s, e = int(item[0]), int(item[1])
                if e > s:
                    ignored.append({"start": s, "end": e})
            continue
        if "row_range" in params and isinstance(params["row_range"], (list, tuple)):
            rr = list(params["row_range"])
            if len(rr) >= 2 and int(rr[1]) > int(rr[0]):
                ignored.append({"start": int(rr[0]), "end": int(rr[1])})
                continue
        if "row_indices" in params:
            idxs = sorted(int(i) for i in (params["row_indices"] or []))
            for i in idxs:
                ignored.append({"start": i, "end": i + 1})
            continue
        rr = location.get("row_range")
        if isinstance(rr, (list, tuple)) and len(rr) >= 2 and int(rr[1]) > int(rr[0]):
            ignored.append({"start": int(rr[0]), "end": int(rr[1])})
    return merge_ranges(ignored)


# Cap STEP 0 LLM by row count only — keep full cell / column content.
_SAMPLE_MAX_ROWS = 48


def _sample_windows(
    df: pd.DataFrame,
    signals: list[QualitySignal],
    *,
    max_rows: int = _SAMPLE_MAX_ROWS,
) -> list[dict[str, Any]]:
    """Head + tail + windows around detector hits; row budget only."""
    n = len(df)
    if n == 0:
        return []
    budget = max(16, min(int(max_rows), _SAMPLE_MAX_ROWS))
    spans: list[tuple[int, int]] = []
    head = min(16, n, budget // 3)
    spans.append((0, head))
    if n > head:
        tail = min(16, n - head, budget // 3)
        spans.append((n - tail, n))
    for signal in signals[:6]:
        rr = list(signal.get("row_range") or [0, 0])
        if len(rr) < 2:
            continue
        mid = (int(rr[0]) + int(rr[1])) // 2
        w = 8
        spans.append((max(0, mid - w), min(n, mid + w)))

    # Merge overlapping windows, then trim to row budget.
    merged = merge_ranges(
        [{"start": int(s), "end": int(e)} for s, e in spans if int(e) > int(s)]
    )
    span_pairs = [(int(r["start"]), int(r["end"])) for r in merged]
    rows_out: list[dict[str, Any]] = []
    used = 0
    for start, end in span_pairs:
        if used >= budget:
            break
        take = min(end - start, budget - used)
        chunk = df.iloc[start : start + take]
        for offset, (_, row) in enumerate(chunk.iterrows()):
            abs_i = start + offset
            rows_out.append(
                {
                    "row_index": abs_i,
                    "values": {
                        str(c): (None if pd.isna(v) else str(v))
                        for c, v in row.items()
                    },
                }
            )
        used += take
    return rows_out


def _llm_refine(
    *,
    filename: str,
    header: list[str],
    total_rows: int,
    signals: list[QualitySignal],
    sample_rows: list[dict[str, Any]],
    user_context: str | None = None,
) -> dict[str, Any] | None:
    """Sample LLM. Over budget → drop rows only; then skip if still too large."""
    from app.llm.provider import get_chat_model

    settings = get_settings()
    max_chars = max(2_000, int(settings.file_profile_max_prompt_chars))
    rows = list(sample_rows)
    payload: dict[str, Any] = {
        "filename": filename,
        "header": header,
        "total_data_rows": total_rows,
        "detector_signals": [
            {
                "kind": s.get("kind"),
                "row_range": s.get("row_range"),
                "score": s.get("score"),
                "evidence": {
                    k: (s.get("evidence") or {}).get(k)
                    for k in list((s.get("evidence") or {}).keys())[:6]
                },
            }
            for s in signals[:12]
        ],
        "sample_rows": rows,
    }
    context = str(user_context or "").strip()
    if context:
        payload["user_context"] = context[:4_000]
    body = json.dumps(payload, default=str)
    while len(STRUCTURE_SAMPLE_SYSTEM) + len(body) > max_chars and len(rows) > 8:
        rows = rows[: max(8, len(rows) // 2)]
        payload["sample_rows"] = rows
        body = json.dumps(payload, default=str)
    if len(STRUCTURE_SAMPLE_SYSTEM) + len(body) > max_chars:
        return None

    try:
        llm = get_chat_model(temperature=0)
        structured = llm.with_structured_output(StructureLLMVerdictModel)
        result: StructureLLMVerdictModel = structured.invoke(
            [
                SystemMessage(content=STRUCTURE_SAMPLE_SYSTEM),
                HumanMessage(content=body),
            ]
        )
    except Exception:  # noqa: BLE001
        return None
    return {
        "analysis_status": result.analysis_status,
        "rules": [r.model_dump() for r in result.rules],
        "data_handling": (result.data_handling or "").strip(),
        "needs_user_confirm": bool(result.needs_user_confirm),
    }


def apply_structure_rules(
    total_rows: int, rules: list[dict[str, Any]]
) -> list[dict[str, int]]:
    ignored: list[dict[str, int]] = []
    for rule in rules:
        if str(rule.get("kind") or "") != "ignore_row_range":
            continue
        start = rule.get("start")
        end = rule.get("end")
        if start is None or end is None:
            continue
        s = max(0, min(int(start), total_rows))
        e = max(s, min(int(end), total_rows))
        if e > s:
            ignored.append({"start": s, "end": e})
    return merge_ranges(ignored)


def row_in_ranges(index: int, ranges: list[dict[str, int]]) -> bool:
    for r in ranges:
        if int(r["start"]) <= index < int(r["end"]):
            return True
    return False


def compress_keep_mask(keep: list[bool]) -> tuple[list[dict[str, int]], list[dict[str, int]]]:
    """Convert per-row keep flags into usable / ignored half-open ranges."""
    usable: list[dict[str, int]] = []
    ignored: list[dict[str, int]] = []
    n = len(keep)
    i = 0
    while i < n:
        flag = keep[i]
        j = i + 1
        while j < n and keep[j] == flag:
            j += 1
        bucket = usable if flag else ignored
        bucket.append({"start": i, "end": j})
        i = j
    return usable, ignored


def profile_file_structure(
    content: bytes,
    *,
    filename: str = "upload.csv",
    use_llm: bool | None = None,
    user_context: str | None = None,
) -> dict[str, Any]:
    """Detector-first structure verdict; optional tiny LLM sample for rules."""
    settings = get_settings()
    enabled_llm = settings.file_profile_use_llm if use_llm is None else bool(use_llm)

    try:
        header, data = load_csv_as_text_table(content)
    except Exception as exc:  # noqa: BLE001
        return {
            "analysis_status": "blocked",
            "usable_row_ranges": [],
            "ignored_row_ranges": [],
            "findings": [f"Could not parse CSV as text: {exc}"],
            "data_handling": (
                "Data handling: analysis blocked. "
                f"Could not parse CSV as text: {exc} No aggregations were run."
            ),
            "needs_user_confirm": True,
            "assumptions": [],
            "rules": [],
            "rows_before": 0,
            "rows_after": 0,
        }

    total_rows = len(data)
    df = text_table_to_dataframe(header, data)
    signals = detect_structure_signals(df)
    issues = heuristic_diagnose(signals)
    ignored = _ranges_from_issues(issues)
    findings = [
        f"{issue.get('kind')}: {(issue.get('evidence') or {}).get('reason') or issue.get('kind')}"
        for issue in issues
        if str(issue.get("kind") or "")
        in {
            "repeated_header",
            "stray_block",
            "column_shift",
            "possible_duplicate",
            "exact_duplicate_rows",
            "type_violating_rows",
            "summary_row",
        }
        or str(issue.get("signal_kind") or "")
        in {
            "repeated_header_rows",
            "empty_row_run",
            "type_signature_change",
            "null_pattern_change",
            "duplicate_block",
            "exact_duplicate_rows",
            "type_violating_rows",
        }
    ]
    rules: list[dict[str, Any]] = [
        {
            "kind": "ignore_row_range",
            "start": r["start"],
            "end": r["end"],
            "reason": "detector",
        }
        for r in ignored
    ]
    needs_confirm = any(str(i.get("risk") or "") == "ambiguous" for i in issues)
    assumptions = [
        "STEP 0 used detectors (including duplicates; not a full-file LLM dump).",
    ]

    llm_meta: dict[str, Any] | None = None
    if enabled_llm and total_rows > 0:
        sample = _sample_windows(df, signals, max_rows=_SAMPLE_MAX_ROWS)
        llm_meta = _llm_refine(
            filename=filename,
            header=header,
            total_rows=total_rows,
            signals=signals,
            sample_rows=sample,
            user_context=user_context,
        )
        if llm_meta:
            assumptions.append(
                f"LLM refined rules from ≤{_SAMPLE_MAX_ROWS} sample rows + signals."
            )
            llm_ignored = apply_structure_rules(total_rows, llm_meta.get("rules") or [])
            ignored = merge_ranges([*ignored, *llm_ignored])
            for rule in llm_meta.get("rules") or []:
                rules.append(dict(rule))
            needs_confirm = needs_confirm or bool(llm_meta.get("needs_user_confirm"))
            if llm_meta.get("data_handling"):
                assumptions.append(str(llm_meta["data_handling"]))
        else:
            assumptions.append(
                "LLM sample skipped or failed (prompt budget / API); "
                "using detector ranges only."
            )

    ignored = merge_ranges(ignored)
    usable = subtract_ranges(
        [{"start": 0, "end": total_rows}] if total_rows else [],
        ignored,
    )
    usable_rows = sum(r["end"] - r["start"] for r in usable)
    if usable_rows <= 0:
        status: AnalysisStatus = "blocked"
        usable = []
    elif ignored:
        status = "partial"
    else:
        status = "ready"

    if llm_meta and llm_meta.get("analysis_status") == "blocked" and not usable:
        status = "blocked"

    handling = (
        f"Data handling: status={status}; "
        f"usable={usable}; ignored={ignored}. "
        "Detectors marked structural junk; confirm in the data table if needed."
    )
    if llm_meta and llm_meta.get("data_handling"):
        handling = str(llm_meta["data_handling"])
        if not handling.lower().startswith("data handling"):
            handling = f"Data handling: {handling}"

    verdict = {
        "analysis_status": status,
        "usable_row_ranges": usable,
        "ignored_row_ranges": ignored,
        "findings": [f for f in findings if f],
        "data_handling": handling,
        "needs_user_confirm": bool(needs_confirm or status == "partial"),
        "assumptions": assumptions,
        "rules": rules,
        "signal_kinds": sorted(
            {str(s.get("kind")) for s in signals if s.get("kind")}
        ),
        "rows_before": total_rows,
        "rows_after": usable_rows,
        "document_parts": 0,
        "parts_sent": 0,
        "parts_sampled": True,
        "profile_batches": 0,
    }
    return cacheable_file_profile(verdict) | {
        "rules": rules,
        "signal_kinds": verdict["signal_kinds"],
        "header": header,
    }

