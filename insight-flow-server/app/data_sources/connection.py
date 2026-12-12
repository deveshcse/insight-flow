"""Build engines from stored DataSource rows (decrypt password)."""

from __future__ import annotations

from sqlalchemy.engine import Engine

from app.connectors.postgres_connector import (
    build_postgres_url,
    create_postgres_engine,
)
from app.core.credential_crypto import decrypt_secret
from app.data_sources.models import DataSource


def engine_for_data_source(source: DataSource) -> Engine:
    password = decrypt_secret(source.password_ciphertext)
    url = build_postgres_url(
        host=source.host,
        port=source.port,
        database=source.database_name,
        username=source.username,
        password=password,
        ssl_mode=source.ssl_mode or "prefer",
    )
    return create_postgres_engine(url)
