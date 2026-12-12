"""Schema list + lightweight table profiling for data sources."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.connectors.postgres_connector import PostgresConnectorError, list_schema
from app.connectors.postgres_table_profiler import profile_tables
from app.data_sources.connection import engine_for_data_source
from app.data_sources.schemas import (
    DataSourceSchemaResponse,
    SchemaColumn,
    SchemaTable,
)
from app.data_sources.service import _owned


async def get_schema(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> DataSourceSchemaResponse:
    row = await _owned(session, user=user, data_source_id=data_source_id)
    engine = engine_for_data_source(row)
    try:
        tables_raw = list_schema(engine)
        profiled = profile_tables(engine, tables_raw)
        tables = [
            SchemaTable(
                name=str(table["name"]),
                row_count=table.get("row_count"),
                profiled=bool(table.get("profiled")),
                profile_error=table.get("profile_error"),
                columns=[
                    SchemaColumn(
                        name=str(col["name"]),
                        data_type=str(col.get("data_type") or ""),
                        nullable=bool(col.get("nullable", True)),
                        null_fraction=col.get("null_fraction"),
                        distinct_count=col.get("distinct_count"),
                        min_value=(
                            None
                            if col.get("min_value") is None
                            else str(col.get("min_value"))
                        ),
                        max_value=(
                            None
                            if col.get("max_value") is None
                            else str(col.get("max_value"))
                        ),
                        sample_values=[
                            str(sample)
                            for sample in (col.get("sample_values") or [])
                        ],
                    )
                    for col in table.get("columns") or []
                ],
            )
            for table in profiled
        ]
        row.schema_cache = {
            "tables": [table.model_dump() for table in tables],
            "profiled_at": datetime.now(UTC).isoformat(),
        }
        session.add(row)
        await session.commit()
        return DataSourceSchemaResponse(tables=tables, cached=False)
    except PostgresConnectorError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Schema inspection failed: {exc}",
        ) from exc
    finally:
        engine.dispose()
