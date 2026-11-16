"""Load CSV bytes into DuckDB and run validated read-only SQL."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import duckdb
import sqlglot
from sqlglot import exp

TABLE_NAME = "data"
DEFAULT_ROW_LIMIT = 200


class CsvConnectorError(Exception):
    """Raised when CSV loading or SQL execution fails."""


class CsvConnector:
    """In-memory DuckDB connector for a single CSV document."""

    def __init__(self, content: bytes, *, table_name: str = TABLE_NAME) -> None:
        if not content:
            raise CsvConnectorError("CSV content is empty")
        self.table_name = table_name
        self._tmp = tempfile.NamedTemporaryFile(
            suffix=".csv", delete=False, prefix="insightflow_"
        )
        self._tmp.write(content)
        self._tmp.flush()
        self._tmp.close()
        self._path = Path(self._tmp.name)
        self._conn = duckdb.connect(database=":memory:")
        # read_csv_auto handles headers/types; quote table for safety
        self._conn.execute(
            f"""
            CREATE TABLE "{self.table_name}" AS
            SELECT * FROM read_csv_auto(?, header=true, sample_size=-1)
            """,
            [str(self._path)],
        )

    def schema_summary(self) -> list[dict[str, str]]:
        rows = self._conn.execute(
            f'DESCRIBE SELECT * FROM "{self.table_name}"'
        ).fetchall()
        # DuckDB DESCRIBE: column_name, column_type, null, key, default, extra
        return [{"name": str(r[0]), "dtype": str(r[1])} for r in rows]

    def execute_sql(
        self, sql: str, *, row_limit: int = DEFAULT_ROW_LIMIT
    ) -> dict[str, Any]:
        validated = validate_readonly_select(sql, allowed_table=self.table_name)
        limited = _apply_limit(validated, row_limit)
        try:
            result = self._conn.execute(limited)
            columns = [d[0] for d in result.description]
            rows = result.fetchall()
        except Exception as exc:  # noqa: BLE001
            raise CsvConnectorError(f"Query failed: {exc}") from exc

        preview = [
            {
                columns[i]: _jsonable(value)
                for i, value in enumerate(row)
            }
            for row in rows
        ]
        return {
            "sql": limited,
            "columns": columns,
            "row_count": len(preview),
            "rows": preview,
            "truncated": len(preview) >= row_limit,
        }

    def close(self) -> None:
        try:
            self._conn.close()
        finally:
            try:
                self._path.unlink(missing_ok=True)
            except OSError:
                pass

    def __enter__(self) -> CsvConnector:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


def validate_readonly_select(sql: str, *, allowed_table: str = TABLE_NAME) -> str:
    text = (sql or "").strip().rstrip(";")
    if not text:
        raise CsvConnectorError("SQL is empty")
    if ";" in text:
        raise CsvConnectorError("Multiple SQL statements are not allowed")

    try:
        statements = sqlglot.parse(text, read="duckdb")
    except sqlglot.errors.ParseError as exc:
        raise CsvConnectorError(f"Invalid SQL: {exc}") from exc

    if len(statements) != 1 or statements[0] is None:
        raise CsvConnectorError("Exactly one SQL statement is required")

    statement = statements[0]
    if not isinstance(statement, exp.Select):
        raise CsvConnectorError("Only SELECT queries are allowed")

    # Reject mutating / dangerous constructs that can appear in WITH/SELECT trees.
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
            raise CsvConnectorError("Only read-only SELECT queries are allowed")

    tables = {
        (t.name or "").lower()
        for t in statement.find_all(exp.Table)
        if t.name
    }
    if not tables:
        raise CsvConnectorError("Query must reference the data table")
    allowed = {allowed_table.lower()}
    unexpected = tables - allowed
    if unexpected:
        raise CsvConnectorError(
            f"Query may only reference table '{allowed_table}', got: {sorted(unexpected)}"
        )

    return statement.sql(dialect="duckdb")


def _apply_limit(sql: str, row_limit: int) -> str:
    statement = sqlglot.parse_one(sql, read="duckdb")
    assert isinstance(statement, exp.Select)
    if statement.args.get("limit") is None:
        statement = statement.limit(row_limit)
    return statement.sql(dialect="duckdb")


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:  # noqa: BLE001
            return str(value)
    return str(value)
