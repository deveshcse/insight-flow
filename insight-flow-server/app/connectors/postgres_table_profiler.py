"""Lightweight read-only Postgres table profiling (not CSV STEP 0)."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.connectors.postgres_connector import (
    DEFAULT_STATEMENT_TIMEOUT_MS,
    PostgresConnectorError,
)

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MAX_TABLES = 25
MAX_COLUMNS = 15
SAMPLE_VALUES = 5

_NUMERIC_TYPES = {
    "smallint",
    "integer",
    "bigint",
    "decimal",
    "numeric",
    "real",
    "double precision",
    "money",
}
_TEMPORAL_TYPES = {
    "date",
    "timestamp without time zone",
    "timestamp with time zone",
    "time without time zone",
    "time with time zone",
}


def quote_ident(name: str) -> str:
    if not _IDENT.match(name or ""):
        raise PostgresConnectorError(f"Unsafe identifier: {name!r}")
    return f'"{name}"'


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # noqa: BLE001
            return str(value)
    return str(value)


def _supports_minmax(data_type: str) -> bool:
    lowered = (data_type or "").lower()
    return lowered in _NUMERIC_TYPES or lowered in _TEMPORAL_TYPES


def profile_tables(
    engine: Engine,
    tables: list[dict[str, Any]],
    *,
    statement_timeout_ms: int = DEFAULT_STATEMENT_TIMEOUT_MS,
) -> list[dict[str, Any]]:
    """Attach row_count + per-column stats onto schema table dicts."""
    profiled: list[dict[str, Any]] = []
    with engine.connect() as conn:
        conn.execute(
            text(f"SET LOCAL statement_timeout = {int(statement_timeout_ms)}")
        )
        for table in tables[:MAX_TABLES]:
            table_name = str(table.get("name") or "")
            columns = list(table.get("columns") or [])[:MAX_COLUMNS]
            try:
                profiled.append(
                    _profile_one_table(conn, table_name=table_name, columns=columns)
                )
            except Exception as exc:  # noqa: BLE001
                profiled.append(
                    {
                        "name": table_name,
                        "columns": columns,
                        "row_count": None,
                        "profiled": False,
                        "profile_error": str(exc)[:240],
                    }
                )
    return profiled


def _profile_one_table(
    conn: Any, *, table_name: str, columns: list[dict[str, Any]]
) -> dict[str, Any]:
    quoted_table = quote_ident(table_name)
    row_count = conn.execute(text(f"SELECT COUNT(*) FROM {quoted_table}")).scalar()
    row_count_int = int(row_count or 0)

    profiled_columns: list[dict[str, Any]] = []
    for column in columns:
        col_name = str(column.get("name") or "")
        data_type = str(column.get("data_type") or "")
        nullable = bool(column.get("nullable", True))
        quoted_col = quote_ident(col_name)
        stats_sql = (
            f"SELECT "
            f"COUNT(*) FILTER (WHERE {quoted_col} IS NULL) AS nulls, "
            f"COUNT(DISTINCT {quoted_col}) AS distinct_count"
        )
        if _supports_minmax(data_type):
            stats_sql += (
                f", MIN({quoted_col}) AS min_value, MAX({quoted_col}) AS max_value"
            )
        stats_sql += f" FROM {quoted_table}"
        stats = conn.execute(text(stats_sql)).mappings().one()
        nulls = int(stats["nulls"] or 0)
        null_fraction = (
            round(nulls / row_count_int, 4) if row_count_int > 0 else None
        )
        samples = conn.execute(
            text(
                f"SELECT {quoted_col}::text AS sample "
                f"FROM {quoted_table} "
                f"WHERE {quoted_col} IS NOT NULL "
                f"LIMIT {SAMPLE_VALUES}"
            )
        ).scalars().all()
        profiled_columns.append(
            {
                "name": col_name,
                "data_type": data_type,
                "nullable": nullable,
                "null_fraction": null_fraction,
                "distinct_count": int(stats["distinct_count"] or 0),
                "min_value": (
                    None
                    if "min_value" not in stats
                    else _jsonable(stats["min_value"])
                ),
                "max_value": (
                    None
                    if "max_value" not in stats
                    else _jsonable(stats["max_value"])
                ),
                "sample_values": [
                    str(value) for value in samples if value is not None
                ][:SAMPLE_VALUES],
            }
        )

    return {
        "name": table_name,
        "columns": profiled_columns,
        "row_count": row_count_int,
        "profiled": True,
        "profile_error": None,
    }
