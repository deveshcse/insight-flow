"""Read-only Postgres connector for user-owned data sources."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote_plus

import sqlglot
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlglot import exp

DEFAULT_ROW_LIMIT = 500
DEFAULT_STATEMENT_TIMEOUT_MS = 15_000


class PostgresConnectorError(Exception):
    """Raised when connection, validation, or query execution fails."""


def build_postgres_url(
    *,
    host: str,
    port: int,
    database: str,
    username: str,
    password: str,
    ssl_mode: str = "prefer",
) -> str:
    user = quote_plus(username)
    pwd = quote_plus(password)
    ssl = quote_plus(ssl_mode or "prefer")
    return (
        f"postgresql+psycopg://{user}:{pwd}@{host}:{int(port)}/{database}"
        f"?sslmode={ssl}"
    )


def create_postgres_engine(url: str) -> Engine:
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=1,
        max_overflow=0,
        connect_args={"connect_timeout": 10},
    )


def validate_readonly_sql(sql: str) -> str:
    text_sql = (sql or "").strip().rstrip(";")
    if not text_sql:
        raise PostgresConnectorError("SQL is empty")
    if ";" in text_sql:
        raise PostgresConnectorError("Multiple SQL statements are not allowed")
    try:
        statements = sqlglot.parse(text_sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise PostgresConnectorError(f"Invalid SQL: {exc}") from exc
    if len(statements) != 1 or statements[0] is None:
        raise PostgresConnectorError("Exactly one SQL statement is required")
    statement = statements[0]
    if not isinstance(statement, (exp.Select, exp.Union)):
        raise PostgresConnectorError("Only SELECT / WITH queries are allowed")
    forbidden = (
        exp.Insert,
        exp.Update,
        exp.Delete,
        exp.Drop,
        exp.Create,
        exp.Alter,
        exp.Command,
        exp.Copy,
        exp.Merge,
        exp.TruncateTable,
    )
    for node in statement.walk():
        if isinstance(node, forbidden):
            raise PostgresConnectorError("Only read-only SELECT queries are allowed")
    return statement.sql(dialect="postgres")


def _apply_limit(sql: str, row_limit: int) -> str:
    statement = sqlglot.parse_one(sql, read="postgres")
    if isinstance(statement, exp.Select) and statement.args.get("limit") is None:
        statement = statement.limit(row_limit)
        return statement.sql(dialect="postgres")
    return sql


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    # Keep numerics numeric so scheduled-report charts can detect series.
    try:
        from decimal import Decimal

        if isinstance(value, Decimal):
            return float(value)
    except Exception:  # noqa: BLE001
        pass
    # Postgres INTERVAL / datetime.timedelta — seconds (not "2 days, 9:10:00").
    if hasattr(value, "total_seconds") and not hasattr(value, "year"):
        try:
            return float(value.total_seconds())
        except Exception:  # noqa: BLE001
            pass
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # noqa: BLE001
            return str(value)
    return str(value)


def test_connection(engine: Engine) -> dict[str, Any]:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        version = conn.execute(text("SHOW server_version")).scalar()
    return {"ok": True, "server_version": str(version or "")}


def list_schema(
    engine: Engine, *, schema_name: str = "public"
) -> list[dict[str, Any]]:
    query = text(
        """
        SELECT c.table_name, c.column_name, c.data_type, c.is_nullable
        FROM information_schema.columns c
        JOIN information_schema.tables t
          ON t.table_schema = c.table_schema
         AND t.table_name = c.table_name
        WHERE c.table_schema = :schema
          AND t.table_type = 'BASE TABLE'
        ORDER BY c.table_name, c.ordinal_position
        """
    )
    tables: dict[str, dict[str, Any]] = {}
    with engine.connect() as conn:
        rows = conn.execute(query, {"schema": schema_name}).mappings().all()
    for row in rows:
        table_name = str(row["table_name"])
        entry = tables.setdefault(
            table_name, {"name": table_name, "columns": []}
        )
        entry["columns"].append(
            {
                "name": str(row["column_name"]),
                "data_type": str(row["data_type"]),
                "nullable": str(row["is_nullable"]).upper() == "YES",
            }
        )
    return list(tables.values())


def run_readonly_query(
    engine: Engine,
    sql: str,
    *,
    row_limit: int = DEFAULT_ROW_LIMIT,
    statement_timeout_ms: int = DEFAULT_STATEMENT_TIMEOUT_MS,
) -> dict[str, Any]:
    validated = validate_readonly_sql(sql)
    limited = _apply_limit(validated, row_limit)
    with engine.connect() as conn:
        conn.execute(
            text(f"SET LOCAL statement_timeout = {int(statement_timeout_ms)}")
        )
        result = conn.execute(text(limited))
        columns = list(result.keys())
        raw_rows = result.fetchmany(row_limit)
    rows = [
        {col: _jsonable(val) for col, val in zip(columns, row, strict=True)}
        for row in raw_rows
    ]
    return {
        "sql": limited,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "truncated": len(rows) >= row_limit,
    }
