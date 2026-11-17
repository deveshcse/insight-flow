"""Typed contracts for the general data-quality analyst."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

SignalKind = Literal[
    "repeated_header_rows",
    "empty_row_run",
    "empty_column_run",
    "null_pattern_change",
    "type_signature_change",
    "column_role_mismatch",
    "duplicate_block",
    "exact_duplicate_rows",
    "type_violating_rows",
    "numeric_as_text",
    "mixed_numeric_format",
    "categorical_variants",
    "summary_rows",
    "sentinel_values",
    "mixed_granularity",
]

IssueKind = SignalKind

FixOp = Literal[
    "drop_rows",
    "split_segments",
    "realign_columns",
    "coerce_numeric",
    "normalize_categories",
    "exclude_duplicate_segment",
    "flag_rows",
]

RiskLevel = Literal["safe", "ambiguous"]


class QualitySignal(TypedDict, total=False):
    kind: SignalKind
    columns: list[str]
    row_range: list[int]  # [start, end) inclusive-exclusive style stored as [start, end]
    evidence: dict[str, Any]
    samples: list[Any]
    score: float


class ProposedFix(TypedDict, total=False):
    op: FixOp
    params: dict[str, Any]


class QualityIssue(TypedDict, total=False):
    kind: IssueKind
    location: dict[str, Any]
    evidence: dict[str, Any]
    proposed_fix: ProposedFix
    confidence: float
    risk: RiskLevel
    signal_kind: SignalKind


class QualityDiagnosis(TypedDict, total=False):
    issues: list[QualityIssue]


class AppliedFix(TypedDict, total=False):
    op: FixOp
    params: dict[str, Any]
    reason: str
    risk: RiskLevel
    confidence: float
    rows_before: int
    rows_after: int
    auto_applied: bool
    warning: str


class QualityReport(TypedDict, total=False):
    # Public / synthesizer-facing contract
    issues_found: int
    applied: list[dict[str, Any]]
    excluded_by_default: list[dict[str, Any]]
    normalizations: list[dict[str, Any]]
    residual_signals: list[QualitySignal]
    # Internal detail retained for agents / debugging
    signals: list[QualitySignal]
    issues: list[QualityIssue]
    applied_fixes: list[AppliedFix]
    deferred: list[QualityIssue]
    warnings: list[str]
    rows_before: int
    rows_after: int
    summary: str
    implicit_filters: list[str]
    flagged_row_indices: list[int]
