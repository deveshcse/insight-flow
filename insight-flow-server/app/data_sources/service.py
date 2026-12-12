"""Data source CRUD, test connection, and schema browse."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.connectors.postgres_connector import (
    PostgresConnectorError,
    build_postgres_url,
    create_postgres_engine,
    list_schema,
    test_connection,
)
from app.core.credential_crypto import encrypt_secret
from app.data_sources import repository as repo
from app.data_sources.connection import engine_for_data_source
from app.data_sources.models import DataSource
from app.data_sources.schemas import (
    DataSourceConnectionProbe,
    DataSourceCreate,
    DataSourcePublic,
    DataSourceSchemaResponse,
    DataSourceTestResult,
    DataSourceUpdate,
    SchemaColumn,
    SchemaTable,
)


def _public(row: DataSource) -> DataSourcePublic:
    return DataSourcePublic.model_validate(row)


async def create_data_source(
    session: AsyncSession, *, user: User, payload: DataSourceCreate
) -> DataSourcePublic:
    row = await repo.create_data_source(
        session,
        user_id=user.id,
        name=payload.name.strip(),
        engine=payload.engine,
        host=payload.host.strip(),
        port=payload.port,
        database_name=payload.database_name.strip(),
        username=payload.username.strip(),
        password_ciphertext=encrypt_secret(payload.password),
        ssl_mode=payload.ssl_mode.strip() or "prefer",
    )
    await session.commit()
    return _public(row)


async def list_data_sources(
    session: AsyncSession, *, user: User
) -> list[DataSourcePublic]:
    rows = await repo.list_for_user(session, user.id)
    return [_public(row) for row in rows]


async def get_data_source(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> DataSourcePublic:
    row = await _owned(session, user=user, data_source_id=data_source_id)
    return _public(row)


async def update_data_source(
    session: AsyncSession,
    *,
    user: User,
    data_source_id: UUID,
    payload: DataSourceUpdate,
) -> DataSourcePublic:
    row = await _owned(session, user=user, data_source_id=data_source_id)
    data = payload.model_dump(exclude_unset=True)
    if "password" in data:
        password = data.pop("password")
        if password:
            row.password_ciphertext = encrypt_secret(password)
    for key, value in data.items():
        if value is not None and hasattr(row, key):
            setattr(row, key, value.strip() if isinstance(value, str) else value)
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return _public(row)


async def delete_data_source(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> None:
    row = await _owned(session, user=user, data_source_id=data_source_id)
    await repo.delete_data_source(session, row)
    await session.commit()


async def probe_connection(payload: DataSourceConnectionProbe) -> DataSourceTestResult:
    """Test credentials without persisting a data source."""
    url = build_postgres_url(
        host=payload.host.strip(),
        port=payload.port,
        database=payload.database_name.strip(),
        username=payload.username.strip(),
        password=payload.password,
        ssl_mode=payload.ssl_mode.strip() or "prefer",
    )
    engine = create_postgres_engine(url)
    try:
        result = test_connection(engine)
        return DataSourceTestResult(
            ok=True, server_version=result.get("server_version")
        )
    except Exception as exc:  # noqa: BLE001
        return DataSourceTestResult(ok=False, detail=str(exc))
    finally:
        engine.dispose()


async def test_data_source(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> DataSourceTestResult:
    row = await _owned(session, user=user, data_source_id=data_source_id)
    engine = engine_for_data_source(row)
    try:
        result = test_connection(engine)
        row.last_tested_at = datetime.now(UTC)
        row.last_test_ok = True
        session.add(row)
        await session.commit()
        return DataSourceTestResult(
            ok=True, server_version=result.get("server_version")
        )
    except Exception as exc:  # noqa: BLE001
        row.last_tested_at = datetime.now(UTC)
        row.last_test_ok = False
        session.add(row)
        await session.commit()
        return DataSourceTestResult(ok=False, detail=str(exc))
    finally:
        engine.dispose()


async def get_schema(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> DataSourceSchemaResponse:
    row = await _owned(session, user=user, data_source_id=data_source_id)
    engine = engine_for_data_source(row)
    try:
        tables_raw = list_schema(engine)
        tables = [
            SchemaTable(
                name=t["name"],
                columns=[SchemaColumn(**c) for c in t.get("columns") or []],
            )
            for t in tables_raw
        ]
        row.schema_cache = {"tables": [t.model_dump() for t in tables]}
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


async def _owned(
    session: AsyncSession, *, user: User, data_source_id: UUID
) -> DataSource:
    row = await repo.get_for_user(
        session, data_source_id=data_source_id, user_id=user.id
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Data source not found"
        )
    return row
