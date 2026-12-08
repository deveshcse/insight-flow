"""Connectivity vs schema classification for HTTP error mapping."""

from __future__ import annotations

from sqlalchemy.exc import DBAPIError, OperationalError

from app.core.db_connectivity import is_db_connectivity_error


class ProgrammingError(Exception):
    """Name matches asyncpg/SQLAlchemy programming errors in cause walks."""


def test_dbapi_programming_error_is_not_connectivity() -> None:
    wrapped = DBAPIError(
        "SELECT …",
        {},
        ProgrammingError("column users.product_tour_completed does not exist"),
        connection_invalidated=False,
    )
    assert is_db_connectivity_error(wrapped) is False


def test_connection_refused_operational_error_is_connectivity() -> None:
    exc = OperationalError(
        "SELECT 1",
        {},
        OSError("connection refused"),
    )
    assert is_db_connectivity_error(exc) is True


def test_timeout_is_connectivity() -> None:
    assert is_db_connectivity_error(TimeoutError("timed out")) is True
