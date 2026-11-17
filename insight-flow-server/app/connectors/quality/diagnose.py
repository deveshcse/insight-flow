"""LLM structured diagnosis over quality signals (never invents issues)."""

from __future__ import annotations

import json
from typing import Any, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.connectors.quality.types import (
    QualityDiagnosis,
    QualityIssue,
    QualitySignal,
)

ALLOWED_OPS = (
    "drop_rows",
    "split_segments",
    "realign_columns",
    "coerce_numeric",
    "normalize_categories",
    "exclude_duplicate_segment",
    "flag_rows",
)


class ProposedFixModel(BaseModel):
    op: Literal[
        "drop_rows",
        "split_segments",
        "realign_columns",
        "coerce_numeric",
        "normalize_categories",
        "exclude_duplicate_segment",
        "flag_rows",
    ]
    params: dict[str, Any] = Field(default_factory=dict)


class QualityIssueModel(BaseModel):
    kind: str
    location: dict[str, Any] = Field(default_factory=dict)
    evidence: dict[str, Any] = Field(default_factory=dict)
    proposed_fix: ProposedFixModel
    confidence: float = Field(ge=0, le=1)
    risk: Literal["safe", "ambiguous"] = "ambiguous"
    signal_kind: str | None = None


class QualityDiagnosisModel(BaseModel):
    issues: list[QualityIssueModel] = Field(default_factory=list)


def diagnose_quality(
    *,
    signals: list[QualitySignal],
    column_dtypes: dict[str, str],
    region_samples: list[dict[str, Any]],
) -> QualityDiagnosis:
    """Ask the LLM to map signals → issues. Empty signals → no issues."""
    if not signals:
        return {"issues": []}

    # Lazy imports avoid circular import via agents → connectors.quality.
    from app.agents.prompts import QUALITY_DIAGNOSIS_SYSTEM
    from app.llm.provider import get_chat_model

    llm = get_chat_model(temperature=0)
    structured = llm.with_structured_output(QualityDiagnosisModel)
    payload = {
        "signals": signals,
        "column_dtypes": column_dtypes,
        "region_samples": region_samples,
        "allowed_operations": list(ALLOWED_OPS),
    }
    try:
        result: QualityDiagnosisModel = structured.invoke(
            [
                SystemMessage(content=QUALITY_DIAGNOSIS_SYSTEM),
                HumanMessage(content=json.dumps(payload, default=str)),
            ]
        )
    except Exception:  # noqa: BLE001
        return {"issues": heuristic_diagnose(signals)}

    signal_kinds = {str(s.get("kind")) for s in signals}
    issues: list[QualityIssue] = []
    for item in result.issues:
        kind = str(item.kind)
        signal_kind = str(item.signal_kind or kind)
        if signal_kind not in signal_kinds and kind not in signal_kinds:
            continue
        if item.proposed_fix.op not in ALLOWED_OPS:
            continue
        issues.append(
            {
                "kind": kind,  # type: ignore[typeddict-item]
                "location": dict(item.location or {}),
                "evidence": dict(item.evidence or {}),
                "proposed_fix": {
                    "op": item.proposed_fix.op,
                    "params": dict(item.proposed_fix.params or {}),
                },
                "confidence": float(item.confidence),
                "risk": item.risk,
                "signal_kind": signal_kind,  # type: ignore[typeddict-item]
            }
        )
    return {"issues": issues}


def heuristic_diagnose(signals: list[QualitySignal]) -> list[QualityIssue]:
    """Deterministic signal→issue mapping for tests and LLM fallback."""
    issues: list[QualityIssue] = []
    for signal in signals:
        kind = str(signal.get("kind") or "")
        cols = list(signal.get("columns") or [])
        row_range = list(signal.get("row_range") or [0, 0])
        evidence = dict(signal.get("evidence") or {})
        score = float(signal.get("score") or 0.5)
        confidence = min(1.0, max(0.0, score))
        issue_kind = kind
        fix: dict[str, Any]
        risk: str

        if kind == "repeated_header_rows":
            issue_kind = "repeated_header"
            fix = {
                "op": "drop_rows",
                "params": {
                    "row_indices": evidence.get("row_indices")
                    or list(range(row_range[0], row_range[1]))
                },
            }
            risk = "safe"
            confidence = max(confidence, 0.9)
        elif kind == "empty_row_run":
            issue_kind = "stray_block"
            ranges = list(evidence.get("row_ranges") or [])
            idxs = list(evidence.get("row_indices") or [])
            if ranges:
                fix = {"op": "drop_rows", "params": {"row_ranges": ranges}}
            elif idxs:
                fix = {"op": "drop_rows", "params": {"row_indices": idxs}}
            else:
                fix = {"op": "drop_rows", "params": {"row_range": row_range}}
            risk = "safe"
            confidence = max(confidence, 0.9)
            evidence = {
                **evidence,
                "reason": "blank or mostly-empty / sparse rows",
            }
        elif kind == "empty_column_run" and (row_range[1] - row_range[0]) >= 3:
            issue_kind = "stray_block"
            fix = {"op": "drop_rows", "params": {"row_range": row_range}}
            risk = "safe"
            confidence = max(confidence, 0.85)
            evidence = {
                **evidence,
                "reason": "mostly empty columns / different layout",
            }
        elif kind == "type_signature_change" and evidence.get("suggests") == "stacked_tables":
            # Keep primary segment; drop later stacked block (often a duplicate/stray).
            issue_kind = "stray_block"
            fix = {"op": "split_segments", "params": {"row_range": row_range}}
            risk = "safe"
            confidence = max(confidence, 0.85)
            evidence = {
                **evidence,
                "reason": "type signature change suggests stacked / stray block",
            }
        elif kind == "type_signature_change":
            issue_kind = "column_shift"
            fix = {
                "op": "realign_columns",
                "params": {"row_range": row_range, "shift": 1},
            }
            risk = "safe" if confidence >= 0.8 else "ambiguous"
            confidence = max(confidence, 0.8) if risk == "safe" else min(confidence, 0.75)
            evidence = {**evidence, "reason": "per-column type signature changed mid-file"}
        elif kind == "column_role_mismatch":
            issue_kind = "column_shift"
            fix = {
                "op": "realign_columns",
                "params": {"row_range": row_range, "shift": 1},
            }
            risk = "safe" if confidence >= 0.8 else "ambiguous"
            confidence = max(confidence, 0.8) if risk == "safe" else min(confidence, 0.75)
            evidence = {
                **evidence,
                "reason": "values inconsistent with dominant column type in a block",
            }
        elif kind == "duplicate_block":
            issue_kind = "possible_duplicate"
            fix = {
                "op": "exclude_duplicate_segment",
                "params": {"row_range": row_range},
            }
            risk = "ambiguous"
            overlap = evidence.get("overlap")
            evidence = {
                **evidence,
                "reason": (
                    f"row block overlaps {float(overlap):.0%} of an earlier block "
                    f"on inferred keys {evidence.get('key_columns')}"
                    if overlap is not None
                    else "high key overlap with an earlier block"
                ),
                "overridable": True,
            }
        elif kind == "exact_duplicate_rows":
            issue_kind = "exact_duplicate_rows"
            idxs = list(evidence.get("row_indices") or [])
            ranges = list(evidence.get("row_ranges") or [])
            if ranges:
                # Prefer compressed ranges when available.
                fix = {
                    "op": "drop_rows",
                    "params": {"row_ranges": ranges},
                }
            else:
                fix = {
                    "op": "drop_rows",
                    "params": {"row_indices": idxs},
                }
            risk = "safe"
            confidence = max(confidence, 0.95)
            evidence = {
                **evidence,
                "reason": (
                    f"{int(evidence.get('count') or len(idxs))} exact duplicate "
                    "row(s); keeping first occurrence"
                ),
                "overridable": True,
            }
        elif kind == "type_violating_rows":
            issue_kind = "type_violating_rows"
            idxs = list(evidence.get("row_indices") or [])
            ranges = list(evidence.get("row_ranges") or [])
            if ranges:
                fix = {"op": "drop_rows", "params": {"row_ranges": ranges}}
            else:
                fix = {"op": "drop_rows", "params": {"row_indices": idxs}}
            risk = "safe"
            confidence = max(confidence, 0.9)
            cols = evidence.get("columns") or []
            col_bits = ", ".join(
                f"{c.get('column')}={c.get('expected_type')}"
                for c in cols[:4]
                if isinstance(c, dict)
            )
            evidence = {
                **evidence,
                "reason": (
                    f"{int(evidence.get('count') or len(idxs))} row(s) violate "
                    f"column type definition ({col_bits or 'typed columns'})"
                ),
                "overridable": True,
            }
        elif kind in {"numeric_as_text", "mixed_numeric_format"}:
            fix = {"op": "coerce_numeric", "params": {"columns": cols}}
            risk = "safe"
            confidence = max(confidence, 0.85)
        elif kind == "categorical_variants":
            fix = {"op": "normalize_categories", "params": {"columns": cols}}
            risk = "safe"
            confidence = max(confidence, 0.8)
        elif kind == "summary_rows":
            # Only act on statistically confirmed totals.
            idxs = list(evidence.get("statistical_hits") or evidence.get("row_indices") or [])
            if not idxs or not evidence.get("confirmed", True):
                continue
            issue_kind = "summary_row"
            fix = {"op": "flag_rows", "params": {"row_indices": idxs}}
            risk = "ambiguous"
            confidence = max(confidence, 0.85)
            evidence = {
                **evidence,
                "reason": "numeric values equal the sum of other rows",
            }
        elif kind == "sentinel_values":
            fix = {
                "op": "flag_rows",
                "params": {
                    "row_indices": evidence.get("row_indices")
                    or list(range(row_range[0], min(row_range[0] + 1, row_range[1])))
                },
            }
            risk = "ambiguous"
            confidence = min(confidence, 0.65)
        elif kind in {"null_pattern_change", "mixed_granularity"}:
            fix = {"op": "flag_rows", "params": {"row_range": row_range}}
            risk = "ambiguous"
            confidence = min(confidence, 0.6)
        else:
            continue

        issues.append(
            {
                "kind": issue_kind,  # type: ignore[typeddict-item]
                "location": {"columns": cols, "row_range": row_range},
                "evidence": {**evidence, "samples": signal.get("samples") or []},
                "proposed_fix": fix,  # type: ignore[typeddict-item]
                "confidence": confidence,
                "risk": risk,  # type: ignore[typeddict-item]
                "signal_kind": kind,  # type: ignore[typeddict-item]
            }
        )
    return issues


def region_samples_from_signals(
    signals: list[QualitySignal], *, limit: int = 8
) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    for signal in signals[:limit]:
        samples.append(
            {
                "kind": signal.get("kind"),
                "row_range": signal.get("row_range"),
                "columns": signal.get("columns"),
                "samples": (signal.get("samples") or [])[:5],
            }
        )
    return samples
