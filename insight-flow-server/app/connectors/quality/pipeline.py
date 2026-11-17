"""Detect → diagnose → act orchestration with safe/ambiguous policy."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pandas as pd

from app.connectors.quality.diagnose import (
    diagnose_quality,
    heuristic_diagnose,
    region_samples_from_signals,
)
from app.connectors.quality.detectors import detect_all
from app.connectors.quality.fixes import FixValidationError, apply_fix
from app.connectors.quality.types import (
    AppliedFix,
    QualityDiagnosis,
    QualityIssue,
    QualityReport,
    QualitySignal,
)
from app.core.config import get_settings

DiagnoseFn = Callable[..., QualityDiagnosis]


def run_quality_pipeline(
    df: pd.DataFrame,
    *,
    diagnose: DiagnoseFn | None = None,
    use_llm: bool = True,
    confidence_threshold: float | None = None,
) -> tuple[pd.DataFrame, QualityReport]:
    """Run generic quality analysis and apply whitelisted safe fixes.

    Policy:
    - risk=safe and confidence >= threshold → apply and log
    - risk=ambiguous / destructive → do not apply silently:
      exclude_duplicate_segment / split_segments default-exclude with warning;
      other ambiguous ops are deferred (flagged or left for HITL/warnings)
    - Never remove rows without a recorded reason in applied_fixes
    """
    settings = get_settings()
    threshold = (
        float(confidence_threshold)
        if confidence_threshold is not None
        else float(settings.quality_auto_apply_confidence)
    )
    rows_before = int(len(df))
    work = df.copy()
    work.columns = [str(c).strip() for c in work.columns]

    applied: list[AppliedFix] = []
    deferred: list[QualityIssue] = []
    warnings: list[str] = []
    flagged: list[int] = []
    implicit_filters: list[str] = []
    all_issues: list[QualityIssue] = []
    first_signals: list[QualitySignal] = []

    # Up to two detect→act rounds so a subsequent clean is a no-op.
    for round_i in range(2):
        signals = detect_all(work)
        if round_i == 0:
            first_signals = signals
        if not signals:
            break

        dtypes = {str(c): str(work[c].dtype) for c in work.columns}
        samples = region_samples_from_signals(signals)

        if diagnose is not None:
            diagnosis = diagnose(
                signals=signals, column_dtypes=dtypes, region_samples=samples
            )
        elif use_llm and round_i == 0:
            diagnosis = diagnose_quality(
                signals=signals, column_dtypes=dtypes, region_samples=samples
            )
        else:
            diagnosis = {"issues": heuristic_diagnose(signals)}

        issues = list(diagnosis.get("issues") or [])
        all_issues.extend(issues)
        if not issues:
            break

        before_len = len(work)
        work, applied, deferred, warnings, flagged, implicit_filters = _apply_issue_batch(
            work,
            issues,
            threshold=threshold,
            applied=applied,
            deferred=deferred,
            warnings=warnings,
            flagged=flagged,
            implicit_filters=implicit_filters,
        )
        # Stop early when this round made no structural/value change.
        if len(work) == before_len and round_i > 0:
            # Still allow coerce/normalize to settle; break if nothing applied.
            if not any(f.get("op") for f in applied[-3:]):
                break
        if len(work) == before_len and not any(
            str((i.get("proposed_fix") or {}).get("op"))
            in {
                "coerce_numeric",
                "normalize_categories",
                "drop_rows",
                "exclude_duplicate_segment",
                "split_segments",
                "realign_columns",
                "flag_rows",
            }
            for i in issues
        ):
            break

    residual = detect_all(work)
    summary = _summarize(applied, deferred, warnings, rows_before, len(work))
    report: QualityReport = {
        "signals": first_signals,
        "issues": all_issues,
        "applied_fixes": applied,
        "deferred": deferred,
        "warnings": warnings,
        "residual_signals": residual,
        "rows_before": rows_before,
        "rows_after": int(len(work)),
        "summary": summary,
        "implicit_filters": implicit_filters,
        "flagged_row_indices": sorted(set(flagged)),
    }
    return work, report


def _apply_issue_batch(
    work: pd.DataFrame,
    issues: list[QualityIssue],
    *,
    threshold: float,
    applied: list[AppliedFix],
    deferred: list[QualityIssue],
    warnings: list[str],
    flagged: list[int],
    implicit_filters: list[str],
) -> tuple[
    pd.DataFrame,
    list[AppliedFix],
    list[QualityIssue],
    list[str],
    list[int],
    list[str],
]:
    priority = {
        "coerce_numeric": 0,
        "normalize_categories": 1,
        "flag_rows": 2,
        "drop_rows": 3,
        "realign_columns": 4,
        "exclude_duplicate_segment": 5,
        "split_segments": 6,
    }
    ordered = sorted(
        issues,
        key=lambda i: priority.get(
            str((i.get("proposed_fix") or {}).get("op") or ""), 9
        ),
    )
    seen_keys: set[str] = {
        f"{f.get('op')}:{f.get('params')}:{f.get('reason')}" for f in applied
    }

    for issue in ordered:
        proposed = issue.get("proposed_fix") or {}
        op = str(proposed.get("op") or "")
        risk = str(issue.get("risk") or "ambiguous")
        confidence = float(issue.get("confidence") or 0)
        kind = str(issue.get("kind") or "")
        key = f"{op}:{proposed.get('params')}:{kind}"
        if key in seen_keys:
            continue

        should_auto = risk == "safe" and confidence >= threshold
        default_exclude = (
            not should_auto
            and op in {"exclude_duplicate_segment", "split_segments", "drop_rows"}
            and kind
            in {
                "duplicate_block",
                "repeated_header_rows",
                "empty_row_run",
                "type_signature_change",
            }
            and confidence >= max(0.5, threshold - 0.2)
        )

        if not should_auto and not default_exclude:
            if op == "flag_rows" and confidence >= 0.5:
                try:
                    work, log, new_flags = apply_fix(work, issue, auto_applied=True)
                    applied.append(log)
                    flagged.extend(new_flags)
                    implicit_filters.append(f"flagged:{kind}:{log.get('params')}")
                    seen_keys.add(key)
                except FixValidationError as exc:
                    deferred.append(issue)
                    warnings.append(f"Skipped invalid flag fix ({kind}): {exc}")
            else:
                deferred.append(issue)
                warnings.append(_defer_warning(issue))
            continue

        try:
            work, log, new_flags = apply_fix(
                work, issue, auto_applied=should_auto
            )
        except FixValidationError as exc:
            deferred.append(issue)
            warnings.append(f"Skipped invalid fix ({kind}): {exc}")
            continue

        if not should_auto:
            log["warning"] = (
                f"Default-excluded ambiguous '{kind}' "
                f"(confidence={confidence:.2f}). Review before trusting totals."
            )
            warnings.append(log["warning"])
        applied.append(log)
        flagged.extend(new_flags)
        implicit_filters.append(_implicit_filter(log, kind))
        seen_keys.add(key)

    return work, applied, deferred, warnings, flagged, implicit_filters


def format_quality_summary(report: QualityReport | None) -> str:
    if not report:
        return "No data-quality issues detected."
    return str(report.get("summary") or "No data-quality issues detected.")


def _empty_report(rows: int) -> QualityReport:
    return {
        "signals": [],
        "issues": [],
        "applied_fixes": [],
        "deferred": [],
        "warnings": [],
        "residual_signals": [],
        "rows_before": rows,
        "rows_after": rows,
        "summary": "No data-quality issues detected.",
        "implicit_filters": [],
        "flagged_row_indices": [],
    }


def _defer_warning(issue: QualityIssue) -> str:
    kind = issue.get("kind")
    risk = issue.get("risk")
    conf = issue.get("confidence")
    loc = issue.get("location") or {}
    return (
        f"Deferred {risk} issue '{kind}' (confidence={conf}). "
        f"location={loc}. Not applied silently."
    )


def _implicit_filter(log: AppliedFix, kind: str) -> str:
    op = log.get("op")
    params = log.get("params") or {}
    if op in {"drop_rows", "exclude_duplicate_segment", "split_segments"}:
        return f"excluded:{kind}:{params}"
    if op == "flag_rows":
        return f"flagged:{kind}:{params}"
    return f"fixed:{op}:{kind}"


def _summarize(
    applied: list[AppliedFix],
    deferred: list[QualityIssue],
    warnings: list[str],
    rows_before: int,
    rows_after: int,
) -> str:
    if not applied and not deferred:
        return "No data-quality issues detected."
    parts = [
        f"Quality: {len(applied)} fix(es) applied, {len(deferred)} deferred; "
        f"rows {rows_before}→{rows_after}."
    ]
    for fix in applied[:4]:
        parts.append(
            f"{fix.get('op')} ({fix.get('reason')}: "
            f"{fix.get('rows_before')}→{fix.get('rows_after')})"
        )
    if warnings:
        parts.append(warnings[0])
    return " ".join(parts)
