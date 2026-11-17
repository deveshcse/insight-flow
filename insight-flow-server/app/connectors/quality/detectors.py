"""Deterministic, generic data-quality detectors (no LLM, no column-name literals)."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any

import numpy as np
import pandas as pd

from app.connectors.quality.types import QualitySignal

# Generic tokens only — not dataset- or column-specific.
_SUMMARY_TOKEN = re.compile(
    r"^\s*(grand\s+)?(sub)?totals?\s*$|^\s*all\s*$|^\s*overall\s*$|^\s*sum\s*$|"
    r"^\s*average\s*$|^\s*mean\s*$",
    re.I,
)
_CURRENCY_OR_SEP = re.compile(r"[,$€£¥%\s]")
_DATEISH = re.compile(
    r"^\d{1,4}[-/\.]\d{1,2}([-/\.]\d{1,4})?$"
    r"|^\d{4}$"
    r"|^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s\-]?\d{0,4}$",
    re.I,
)
_SENTINELS = {-1, 9999, 99999, -999, -9999}
_NULLISH = re.compile(r"^\s*(n/?a|null|none|nil|-|—|\.+)?\s*$", re.I)
_DEFAULT_BLOCK = 25
# Single blank/sparse rows should be ignored, not only long runs.
_MIN_EMPTY_RUN = 1
# Row is emptyish when this fraction of (non-index) cells are blank/N/A/-.
_EMPTY_ROW_FRAC = 0.7
_MIN_DUP_OVERLAP = 0.7
# Column must be this dominant before we trust its "definition".
_TYPE_DEFINITION_RATE = 0.7


def _block_size(n_rows: int) -> int:
    """Adaptive row-block size so small files still get signature/overlap checks."""
    if n_rows < 6:
        return max(2, n_rows // 2 or 1)
    if n_rows < 50:
        return max(3, n_rows // 3)
    return _DEFAULT_BLOCK


def detect_all(df: pd.DataFrame) -> list[QualitySignal]:
    """Run every generic detector and return typed signals with evidence."""
    if df is None or df.empty:
        return []
    work = df.copy()
    work.columns = [str(c).strip() for c in work.columns]
    signals: list[QualitySignal] = []
    signals.extend(detect_repeated_header_rows(work))
    signals.extend(detect_empty_row_runs(work))
    signals.extend(detect_empty_column_runs(work))
    signals.extend(detect_null_pattern_changes(work))
    signals.extend(detect_type_signature_changes(work))
    signals.extend(detect_column_role_mismatch(work))
    signals.extend(detect_duplicate_blocks(work))
    signals.extend(detect_exact_duplicate_rows(work))
    signals.extend(detect_type_violating_rows(work))
    signals.extend(detect_numeric_as_text(work))
    signals.extend(detect_mixed_numeric_formats(work))
    signals.extend(detect_categorical_variants(work))
    signals.extend(detect_summary_rows(work))
    signals.extend(detect_sentinel_values(work))
    signals.extend(detect_mixed_granularity(work))
    return signals


def detect_repeated_header_rows(df: pd.DataFrame) -> list[QualitySignal]:
    colnames = [str(c).strip().lower() for c in df.columns]
    hits: list[int] = []
    samples: list[Any] = []
    for idx, row in df.iterrows():
        values = [str(v).strip().lower() for v in row.tolist() if pd.notna(v)]
        if not values:
            continue
        matches = sum(1 for v in values if v in colnames)
        if matches >= max(2, int(0.6 * len(colnames))):
            i = int(idx) if isinstance(idx, (int, np.integer)) else int(df.index.get_loc(idx))
            hits.append(i)
            if len(samples) < 5:
                samples.append({str(c): _sample(v) for c, v in row.items()})
    if not hits:
        return []
    return [
        {
            "kind": "repeated_header_rows",
            "columns": list(df.columns.astype(str)),
            "row_range": [min(hits), max(hits) + 1],
            "evidence": {"row_indices": hits, "count": len(hits)},
            "samples": samples,
            "score": min(1.0, 0.5 + 0.1 * len(hits)),
        }
    ]


def detect_empty_row_runs(df: pd.DataFrame) -> list[QualitySignal]:
    """Flag fully blank, index-only, and mostly-empty/sparse rows for ignore."""
    if df is None or df.empty:
        return []
    work = df.reset_index(drop=True)
    columns = [str(c) for c in work.columns.tolist()]
    flags: list[bool] = []
    for pos in range(len(work)):
        flags.append(_row_is_emptyish(work.iloc[pos].tolist(), columns))
    idxs = [i for i, flag in enumerate(flags) if flag]
    if not idxs:
        return []
    runs = _runs_from_mask(np.asarray(flags, dtype=bool))
    signals: list[QualitySignal] = []
    for start, end in runs:
        length = end - start
        if length < _MIN_EMPTY_RUN:
            continue
        signals.append(
            {
                "kind": "empty_row_run",
                "columns": [],
                "row_range": [start, end],
                "evidence": {
                    "length": length,
                    "row_indices": list(range(start, end))[:5000],
                    "reason": "blank_or_sparse_row",
                },
                "samples": _sample_rows(work, start, min(start + 3, end)),
                "score": min(1.0, 0.55 + 0.05 * length),
            }
        )
    # Also emit a summary signal when many sparse rows exist (UI / findings).
    if len(idxs) >= 3:
        signals.append(
            {
                "kind": "empty_row_run",
                "columns": [],
                "row_range": [idxs[0], idxs[-1] + 1],
                "evidence": {
                    "length": len(idxs),
                    "row_indices": idxs[:5000],
                    "row_ranges": _compress_indices(idxs)[:500],
                    "reason": "blank_or_sparse_rows",
                    "truncated": len(idxs) > 5000,
                },
                "samples": _sample_rows(work, idxs[0], min(idxs[0] + 3, len(work))),
                "score": min(1.0, 0.5 + len(idxs) / max(len(work), 1)),
            }
        )
    return signals


def detect_empty_column_runs(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    for col in df.columns:
        series = df[col]
        empty = series.isna() | series.astype("string").fillna("").str.strip().eq("")
        runs = _runs_from_mask(empty.to_numpy())
        long_runs = [(s, e) for s, e in runs if (e - s) >= max(_MIN_EMPTY_RUN, int(0.2 * len(df)))]
        if not long_runs:
            continue
        start, end = max(long_runs, key=lambda r: r[1] - r[0])
        signals.append(
            {
                "kind": "empty_column_run",
                "columns": [str(col)],
                "row_range": [start, end],
                "evidence": {"length": end - start, "runs": long_runs[:5]},
                "samples": [],
                "score": min(1.0, 0.4 + 0.02 * (end - start)),
            }
        )
    return signals


def detect_null_pattern_changes(df: pd.DataFrame) -> list[QualitySignal]:
    block = _block_size(len(df))
    if len(df) < block * 2:
        return []
    patterns: list[tuple[int, int, tuple[bool, ...]]] = []
    for start in range(0, len(df), block):
        end = min(start + block, len(df))
        block_df = df.iloc[start:end]
        pattern = tuple(bool(block_df[c].isna().mean() > 0.5) for c in df.columns)
        patterns.append((start, end, pattern))
    signals: list[QualitySignal] = []
    for i in range(1, len(patterns)):
        prev, cur = patterns[i - 1], patterns[i]
        if prev[2] == cur[2]:
            continue
        changed = [
            str(c)
            for c, a, b in zip(df.columns, prev[2], cur[2], strict=True)
            if a != b
        ]
        if not changed:
            continue
        signals.append(
            {
                "kind": "null_pattern_change",
                "columns": changed,
                "row_range": [cur[0], cur[1]],
                "evidence": {
                    "previous_block": [prev[0], prev[1]],
                    "changed_columns": changed,
                },
                "samples": _sample_rows(df, cur[0], min(cur[0] + 3, cur[1])),
                "score": 0.6,
            }
        )
    return signals


def detect_type_signature_changes(df: pd.DataFrame) -> list[QualitySignal]:
    block = _block_size(len(df))
    if len(df) < block * 2:
        return []
    block_sigs: list[tuple[int, int, dict[str, str]]] = []
    for start in range(0, len(df), block):
        end = min(start + block, len(df))
        sig = {str(c): _type_bucket(df[c].iloc[start:end]) for c in df.columns}
        block_sigs.append((start, end, sig))

    changes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for i in range(1, len(block_sigs)):
        prev, cur = block_sigs[i - 1], block_sigs[i]
        for col in df.columns:
            name = str(col)
            if prev[2][name] == cur[2][name]:
                continue
            if prev[2][name] == "empty" or cur[2][name] == "empty":
                continue
            changes[name].append(
                {
                    "from_block": [prev[0], prev[1]],
                    "to_block": [cur[0], cur[1]],
                    "from_type": prev[2][name],
                    "to_type": cur[2][name],
                }
            )

    signals: list[QualitySignal] = []
    for col, events in changes.items():
        if len(events) < 1:
            continue
        first = events[0]
        row_start = int(first["to_block"][0])
        signals.append(
            {
                "kind": "type_signature_change",
                "columns": [col],
                "row_range": [row_start, min(row_start + block, len(df))],
                "evidence": {
                    "events": events[:5],
                    "suggests": "stacked_tables_or_shifted_columns",
                },
                "samples": _sample_rows(df, max(0, row_start - 2), min(len(df), row_start + 5)),
                "score": min(1.0, 0.55 + 0.1 * len(events)),
            }
        )
    # Also emit a multi-column signal when many columns shift together (stacked tables).
    if len(changes) >= max(2, int(0.4 * len(df.columns))):
        starts = [
            int(ev[0]["to_block"][0])
            for ev in changes.values()
            if ev
        ]
        if starts:
            boundary = Counter(starts).most_common(1)[0][0]
            signals.append(
                {
                    "kind": "type_signature_change",
                    "columns": list(changes.keys()),
                    "row_range": [boundary, min(boundary + block, len(df))],
                    "evidence": {
                        "boundary_row": boundary,
                        "columns_changed": list(changes.keys()),
                        "suggests": "stacked_tables",
                    },
                    "samples": _sample_rows(
                        df, max(0, boundary - 2), min(len(df), boundary + 5)
                    ),
                    "score": 0.85,
                }
            )
    return signals


def detect_column_role_mismatch(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    for col in df.columns:
        series = df[col].dropna()
        if series.empty:
            continue
        dominant = _type_bucket(series)
        if dominant not in {"numeric", "date", "text"}:
            continue
        name = str(col)
        # Role inferred from dominant values, not from the header string.
        mismatches = []
        for v in series.head(200):
            bucket = _value_bucket(v)
            if bucket == "empty":
                continue
            if dominant == "numeric" and bucket not in {"numeric", "text"}:
                continue
            if dominant == "date" and bucket == "numeric":
                continue
            if bucket != dominant and not (
                dominant == "text" and bucket in {"numeric", "date"}
            ):
                # text-dominant columns with date/numeric values are fine;
                # flag when dominant type is numeric/date but values contradict.
                pass
            if dominant in {"numeric", "date"} and bucket not in {dominant, "empty"}:
                mismatches.append(_sample(v))
            # Flag entity-like text columns dominated by date-like strings when
            # uniqueness is high but values look temporal.
            if dominant == "text" and _DATEISH.match(str(v).strip()):
                mismatches.append(_sample(v))

        if dominant == "text":
            dateish_rate = float(
                sum(1 for v in series.head(200) if _DATEISH.match(str(v).strip()))
                / max(len(series.head(200)), 1)
            )
            if dateish_rate >= 0.6 and series.nunique() <= max(40, int(0.5 * len(series))):
                signals.append(
                    {
                        "kind": "column_role_mismatch",
                        "columns": [name],
                        "row_range": [0, len(df)],
                        "evidence": {
                            "dominant_type": dominant,
                            "observed": "date_like_strings",
                            "dateish_rate": round(dateish_rate, 3),
                        },
                        "samples": [_sample(v) for v in series.head(5)],
                        "score": min(1.0, 0.5 + dateish_rate / 2),
                    }
                )
                continue

        if dominant == "numeric":
            continue  # handled by numeric_as_text / mixed formats

        bad = [m for m in mismatches if m is not None]
        if len(bad) >= 3 and dominant == "date":
            text_rate = float(
                sum(1 for v in series.head(200) if _value_bucket(v) == "text")
                / max(len(series.head(200)), 1)
            )
            if text_rate >= 0.3:
                signals.append(
                    {
                        "kind": "column_role_mismatch",
                        "columns": [name],
                        "row_range": [0, len(df)],
                        "evidence": {
                            "dominant_type": dominant,
                            "conflicting_rate": round(text_rate, 3),
                        },
                        "samples": bad[:5],
                        "score": 0.65,
                    }
                )
    return signals


def detect_duplicate_blocks(df: pd.DataFrame) -> list[QualitySignal]:
    block = _block_size(len(df))
    if len(df) < block * 2:
        return []
    key_cols = _infer_key_columns(df)
    if not key_cols:
        return []
    blocks: list[tuple[int, int, set[tuple[Any, ...]]]] = []
    for start in range(0, len(df), block):
        end = min(start + block, len(df))
        keys = _block_keys(df.iloc[start:end], key_cols)
        if keys:
            blocks.append((start, end, keys))
    signals: list[QualitySignal] = []
    for i in range(len(blocks)):
        for j in range(i + 1, len(blocks)):
            a, b = blocks[i], blocks[j]
            if not a[2] or not b[2]:
                continue
            overlap = len(a[2] & b[2]) / max(min(len(a[2]), len(b[2])), 1)
            if overlap < _MIN_DUP_OVERLAP:
                continue
            later = b if b[0] > a[0] else a
            signals.append(
                {
                    "kind": "duplicate_block",
                    "columns": key_cols,
                    "row_range": [later[0], later[1]],
                    "evidence": {
                        "overlap": round(overlap, 3),
                        "block_a": [a[0], a[1]],
                        "block_b": [b[0], b[1]],
                        "key_columns": key_cols,
                    },
                    "samples": _sample_rows(df, later[0], min(later[0] + 3, later[1])),
                    "score": overlap,
                }
            )
    return signals


def detect_exact_duplicate_rows(df: pd.DataFrame) -> list[QualitySignal]:
    """Mark later copies of fully identical rows (keep='first'). No LLM."""
    if df is None or df.empty or len(df) < 2:
        return []
    # Work on positional index so row_range matches STEP 0 / Data tab.
    work = df.reset_index(drop=True)
    mask = work.duplicated(keep="first")
    if not bool(mask.any()):
        return []
    idxs = [int(i) for i in np.flatnonzero(mask.to_numpy())]
    if not idxs:
        return []
    ranges = _compress_indices(idxs)
    return [
        {
            "kind": "exact_duplicate_rows",
            "columns": [str(c) for c in work.columns],
            "row_range": [idxs[0], idxs[-1] + 1],
            "evidence": {
                "count": len(idxs),
                "keep": "first",
                "row_indices": idxs[:5000],
                "row_ranges": ranges[:500],
                "truncated": len(idxs) > 5000 or len(ranges) > 500,
            },
            "samples": _sample_rows(work, idxs[0], min(idxs[0] + 3, len(work))),
            "score": min(1.0, len(idxs) / max(len(work), 1)),
        }
    ]


def detect_type_violating_rows(df: pd.DataFrame) -> list[QualitySignal]:
    """Ignore rows whose values contradict a column's dominant type definition.

    Example: DATE column is mostly dates → rows with plain text / SKU noise,
    empty cells, N/A, or "-" in that cell are flagged.
    """
    if df is None or df.empty:
        return []
    work = df.reset_index(drop=True)
    n = len(work)
    bad = np.zeros(n, dtype=bool)
    column_defs: list[dict[str, Any]] = []
    samples: list[dict[str, Any]] = []

    for col in work.columns:
        series = work[col]
        # Infer definition from real values only (ignore empties for the type vote).
        buckets: list[str] = []
        for v in series.tolist():
            if _is_nullish(v):
                continue
            b = _value_bucket(v)
            if b == "empty":
                continue
            buckets.append(b)
        if len(buckets) < 8:
            continue
        counts = Counter(buckets)
        dominant, dom_n = counts.most_common(1)[0]
        if dominant not in {"date", "numeric"}:
            continue
        rate = dom_n / max(len(buckets), 1)
        if rate < _TYPE_DEFINITION_RATE:
            continue

        col_bad: list[int] = []
        for i, v in enumerate(series.tolist()):
            if _is_nullish(v):
                got = "empty"
            else:
                bucket = _value_bucket(v)
                if bucket == dominant:
                    continue
                # Allow numeric-looking values in date columns only when date-like.
                if dominant == "date" and bucket == "numeric":
                    continue
                if bucket == "empty":
                    got = "empty"
                else:
                    got = bucket
            bad[i] = True
            col_bad.append(i)
            if len(samples) < 8:
                samples.append(
                    {
                        "row_index": i,
                        "column": str(col),
                        "expected": dominant,
                        "got": got,
                        "value": _sample(v),
                    }
                )
        if col_bad:
            column_defs.append(
                {
                    "column": str(col),
                    "expected_type": dominant,
                    "definition_rate": round(rate, 3),
                    "violations": len(col_bad),
                }
            )

    idxs = [int(i) for i in np.flatnonzero(bad)]
    if not idxs or not column_defs:
        return []
    ranges = _compress_indices(idxs)
    return [
        {
            "kind": "type_violating_rows",
            "columns": [c["column"] for c in column_defs],
            "row_range": [idxs[0], idxs[-1] + 1],
            "evidence": {
                "count": len(idxs),
                "columns": column_defs,
                "row_indices": idxs[:5000],
                "row_ranges": ranges[:500],
                "truncated": len(idxs) > 5000 or len(ranges) > 500,
                "samples": samples,
            },
            "samples": samples[:5],
            "score": min(1.0, 0.55 + len(idxs) / max(n, 1)),
        }
    ]


def detect_numeric_as_text(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    for col in df.columns:
        series = df[col]
        if pd.api.types.is_numeric_dtype(series):
            continue
        non_null = series.dropna()
        if non_null.empty:
            continue
        cleaned = non_null.astype("string").str.replace(_CURRENCY_OR_SEP, "", regex=True)
        parsed = pd.to_numeric(cleaned, errors="coerce")
        rate = float(parsed.notna().mean())
        if rate < 0.8:
            continue
        samples = [_sample(v) for v in non_null.head(5)]
        signals.append(
            {
                "kind": "numeric_as_text",
                "columns": [str(col)],
                "row_range": [0, len(df)],
                "evidence": {"parse_rate": round(rate, 3)},
                "samples": samples,
                "score": rate,
            }
        )
    return signals


def detect_mixed_numeric_formats(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    for col in df.columns:
        series = df[col].dropna().astype("string")
        if series.empty:
            continue
        has_currency = bool(series.str.contains(r"[$€£¥]", regex=True, na=False).any())
        has_comma = bool(series.str.contains(r",\d{3}", regex=True, na=False).any())
        has_pct = bool(series.str.contains(r"%", regex=False, na=False).any())
        plain = pd.to_numeric(series.str.replace(_CURRENCY_OR_SEP, "", regex=True), errors="coerce")
        if plain.notna().mean() < 0.5:
            continue
        formats = sum([has_currency, has_comma, has_pct])
        if formats < 1 and not (has_comma and plain.notna().any()):
            continue
        if formats == 0:
            continue
        signals.append(
            {
                "kind": "mixed_numeric_format",
                "columns": [str(col)],
                "row_range": [0, len(df)],
                "evidence": {
                    "has_currency": has_currency,
                    "has_thousands_comma": has_comma,
                    "has_percent": has_pct,
                },
                "samples": [_sample(v) for v in series.head(5)],
                "score": 0.7,
            }
        )
    return signals


def detect_categorical_variants(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    for col in df.columns:
        series = df[col]
        if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_datetime64_any_dtype(series):
            continue
        non_null = series.dropna().astype("string")
        nunique = int(non_null.nunique())
        if nunique < 2 or nunique > 80:
            continue
        groups: dict[str, list[str]] = defaultdict(list)
        for v in non_null.unique().tolist():
            key = _norm_cat(str(v))
            if not key:
                continue
            groups[key].append(str(v))
        variants = {k: vals for k, vals in groups.items() if len(vals) > 1}
        if not variants:
            continue
        # Rare-value clusters: values that appear once while a near-norm exists.
        value_counts = non_null.value_counts()
        rare = [str(v) for v, c in value_counts.items() if c == 1]
        signals.append(
            {
                "kind": "categorical_variants",
                "columns": [str(col)],
                "row_range": [0, len(df)],
                "evidence": {
                    "variant_groups": {k: v for k, v in list(variants.items())[:10]},
                    "rare_value_count": len(rare),
                    "rare_samples": rare[:5],
                },
                "samples": [v for vals in list(variants.values())[:3] for v in vals][:5],
                "score": min(1.0, 0.5 + 0.05 * len(variants)),
            }
        )
    return signals


def detect_summary_rows(df: pd.DataFrame) -> list[QualitySignal]:
    """Detect summary/total rows.

    Whole-cell summary tokens alone are *not* enough to act — a customer named
    like "Total Solutions Ltd" must be kept. Confirmed summaries need the
    statistical check (row numerics ≈ sum of other rows), optionally reinforced
    by a pure summary token such as ``TOTAL``.
    """
    token_hits: list[int] = []
    token_samples: list[Any] = []
    for pos, (_idx, row) in enumerate(df.iterrows()):
        texts = [str(v) for v in row.tolist() if pd.notna(v)]
        if any(_SUMMARY_TOKEN.search(t) for t in texts):
            token_hits.append(pos)
            if len(token_samples) < 5:
                token_samples.append({str(c): _sample(v) for c, v in row.items()})

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    sum_hits: list[int] = []
    if numeric_cols and len(df) >= 3:
        for pos in range(len(df)):
            row_vals = df.iloc[pos][numeric_cols]
            if row_vals.isna().all():
                continue
            others = df.drop(df.index[pos])[numeric_cols]
            if others.empty:
                continue
            # Spec: amount equals the sum of the *other* rows (full-column total).
            # Do NOT treat "equals sum of rows above" alone as a total — that false-
            # positives ordinary values (e.g. 10+20=30).
            col_sums = others.sum(numeric_only=True)
            matched = 0
            compared = 0
            for c in numeric_cols:
                rv = row_vals[c]
                if pd.isna(rv) or pd.isna(col_sums[c]):
                    continue
                compared += 1
                if abs(float(rv) - float(col_sums[c])) <= max(
                    1e-6, 0.01 * abs(float(col_sums[c]))
                ):
                    matched += 1
            if compared >= 1 and matched == compared:
                sum_hits.append(pos)
                continue

            # Running-total (sum of rows above) only when a pure summary token
            # is also present on the same row.
            if pos not in token_hits or pos == 0:
                continue
            above = df.iloc[:pos][numeric_cols]
            if above.empty:
                continue
            above_sums = above.sum(numeric_only=True)
            matched = 0
            compared = 0
            for c in numeric_cols:
                rv = row_vals[c]
                if pd.isna(rv) or pd.isna(above_sums[c]):
                    continue
                compared += 1
                if abs(float(rv) - float(above_sums[c])) <= max(
                    1e-6, 0.01 * abs(float(above_sums[c]))
                ):
                    matched += 1
            if compared >= 1 and matched == compared:
                sum_hits.append(pos)

    # Actionable = statistical confirmation. Token-only never becomes a hit.
    confirmed = sorted(set(sum_hits))
    unconfirmed_tokens = [p for p in token_hits if p not in confirmed]
    if not confirmed:
        return []

    samples = [
        {str(c): _sample(df.iloc[h][c]) for c in df.columns}
        for h in confirmed[:5]
    ]
    return [
        {
            "kind": "summary_rows",
            "columns": [str(c) for c in numeric_cols],
            "row_range": [min(confirmed), max(confirmed) + 1],
            "evidence": {
                "row_indices": confirmed,
                "token_hits": token_hits,
                "statistical_hits": sum_hits,
                "unconfirmed_token_hits": unconfirmed_tokens,
                "confirmed": True,
            },
            "samples": samples or token_samples,
            "score": min(1.0, 0.75 + 0.05 * len(confirmed)),
        }
    ]


def detect_sentinel_values(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    for col in df.columns:
        series = df[col]
        if not pd.api.types.is_numeric_dtype(series):
            continue
        non_null = series.dropna()
        if non_null.empty:
            continue
        found: dict[str, int] = {}
        for s in _SENTINELS:
            count = int((non_null == s).sum())
            if count:
                found[str(s)] = count
        # Zero in a column that is otherwise strictly positive (impossible place).
        if (non_null > 0).mean() > 0.9 and (non_null == 0).any():
            found["0"] = int((non_null == 0).sum())
        # Negative values where the column is otherwise non-negative (qty-like).
        if (non_null >= 0).mean() > 0.9 and (non_null < 0).any():
            neg_n = int((non_null < 0).sum())
            if neg_n:
                found["negative"] = neg_n
        if not found:
            continue
        signals.append(
            {
                "kind": "sentinel_values",
                "columns": [str(col)],
                "row_range": [0, len(df)],
                "evidence": {"sentinels": found},
                "samples": [_sample(v) for v in non_null[non_null.isin(list(_SENTINELS) + [0])].head(5)],
                "score": 0.6,
            }
        )
    return signals


def detect_mixed_granularity(df: pd.DataFrame) -> list[QualitySignal]:
    signals: list[QualitySignal] = []
    for col in df.columns:
        series = df[col]
        if not pd.api.types.is_numeric_dtype(series):
            # Try parse text numerics
            cleaned = series.dropna().astype("string").str.replace(_CURRENCY_OR_SEP, "", regex=True)
            parsed = pd.to_numeric(cleaned, errors="coerce").dropna()
        else:
            parsed = series.dropna()
        if len(parsed) < 8:
            continue
        int_like = (parsed == parsed.round()).mean()
        frac_like = 1.0 - float(int_like)
        if int_like >= 0.25 and frac_like >= 0.25:
            signals.append(
                {
                    "kind": "mixed_granularity",
                    "columns": [str(col)],
                    "row_range": [0, len(df)],
                    "evidence": {
                        "integer_rate": round(float(int_like), 3),
                        "fractional_rate": round(float(frac_like), 3),
                    },
                    "samples": [_sample(v) for v in parsed.head(5)],
                    "score": 0.55,
                }
            )
    return signals


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _runs_from_mask(mask: np.ndarray) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for i, flag in enumerate(mask):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(mask)))
    return runs


def _compress_indices(idxs: list[int]) -> list[list[int]]:
    if not idxs:
        return []
    ranges: list[list[int]] = []
    start = prev = idxs[0]
    for i in idxs[1:]:
        if i == prev + 1:
            prev = i
            continue
        ranges.append([start, prev + 1])
        start = prev = i
    ranges.append([start, prev + 1])
    return ranges


def _is_nullish(value: Any) -> bool:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return True
    if isinstance(value, str) and _NULLISH.match(value):
        return True
    try:
        if pd.isna(value):
            return True
    except Exception:  # noqa: BLE001
        pass
    text = str(value).strip()
    return (not text) or bool(_NULLISH.match(text))


def _row_is_emptyish(values: list[Any], columns: list[str]) -> bool:
    """True for blank rows, index-only rows, or mostly empty/sparse rows."""
    if not values:
        return True
    empty_flags = [_is_nullish(v) for v in values]
    if all(empty_flags):
        return True
    # Common CSV artifact: positional index filled, everything else blank.
    if len(values) >= 2 and all(empty_flags[1:]):
        first = str(columns[0]).strip().lower() if columns else ""
        if first in {"index", "idx", "id", "row", "unnamed: 0"} or first.startswith(
            "unnamed"
        ):
            return True
        # Numeric-looking first cell alone also counts as index-only blank.
        if _value_bucket(values[0]) == "numeric" and all(empty_flags[1:]):
            return True
    empty_n = sum(1 for flag in empty_flags if flag)
    need = max(3, int(np.ceil(_EMPTY_ROW_FRAC * len(values))))
    return empty_n >= need


def _type_bucket(series: pd.Series) -> str:
    non_null = series.dropna()
    if non_null.empty:
        return "empty"
    buckets = Counter(_value_bucket(v) for v in non_null.head(100))
    buckets.pop("empty", None)
    if not buckets:
        return "empty"
    return buckets.most_common(1)[0][0]


_PLAIN_DECIMAL = re.compile(r"^-?\d+(\.\d+)?$")


def _value_bucket(value: Any) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "empty"
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return "date"
    if isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(
        value, bool
    ):
        return "numeric"
    text = str(value).strip()
    if not text or _is_nullish(text):
        return "empty"
    cleaned = _CURRENCY_OR_SEP.sub("", text)
    is_plain_number = False
    try:
        float(cleaned)
        is_plain_number = True
    except ValueError:
        is_plain_number = False
    # "1.00" / "616.56" match a loose date regex — prefer numeric for plain decimals.
    if _DATEISH.match(text):
        if is_plain_number and _PLAIN_DECIMAL.match(cleaned):
            return "numeric"
        return "date"
    if is_plain_number:
        return "numeric"
    return "text"


def _infer_key_columns(df: pd.DataFrame) -> list[str]:
    """Infer join/dedupe keys from dtype + uniqueness — never from name literals."""
    scored: list[tuple[float, str]] = []
    for col in df.columns:
        series = df[col]
        non_null = series.dropna()
        if non_null.empty:
            continue
        uniq = float(non_null.nunique()) / max(len(non_null), 1)
        bucket = _type_bucket(series)
        score = 0.0
        if bucket in {"text", "date"} and uniq >= 0.15:
            score = uniq + 0.2
        elif bucket == "numeric" and uniq >= 0.15:
            # id-like or amount-like: prefer higher uniqueness
            score = uniq + (0.25 if uniq >= 0.5 else 0.05)
        if score >= 0.2:
            scored.append((score, str(col)))
    scored.sort(reverse=True)
    keys = [c for _, c in scored[:3]]
    # Prefer a composite when a single column is low-cardinality.
    if len(keys) >= 2:
        return keys
    return keys


def _block_keys(block: pd.DataFrame, key_cols: list[str]) -> set[tuple[Any, ...]]:
    keys: set[tuple[Any, ...]] = set()
    for _, row in block.iterrows():
        tup = tuple(_sample(row[c]) for c in key_cols)
        if any(v is None or v == "" for v in tup):
            continue
        keys.add(tup)
    return keys


def _norm_cat(value: str) -> str:
    text = value.strip().lower()
    text = re.sub(r"[\s\-_./\\]+", "", text)
    text = re.sub(r"[^\w]", "", text)
    return text


def _sample(value: Any) -> Any:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # noqa: BLE001
            return str(value)
    return value if isinstance(value, (str, int, float, bool)) else str(value)


def _sample_rows(df: pd.DataFrame, start: int, end: int) -> list[dict[str, Any]]:
    start = max(0, start)
    end = min(len(df), end)
    rows: list[dict[str, Any]] = []
    for pos in range(start, end):
        row = df.iloc[pos]
        rows.append({str(c): _sample(row[c]) for c in df.columns})
    return rows
