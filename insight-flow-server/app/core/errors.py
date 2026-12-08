"""Map infrastructure failures to HTTP responses instead of ASGI crashes."""

from __future__ import annotations

import logging
import socket
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError

logger = logging.getLogger(__name__)

DB_UNAVAILABLE_DETAIL = (
    "Database is temporarily unavailable. Check your connection and try again."
)
INTERNAL_DETAIL = "Something went wrong. Please try again."

_SCHEMA_OR_QUERY_NAMES = frozenset(
    {
        "ProgrammingError",
        "IntegrityError",
        "DataError",
        "NotNullViolationError",
        "UniqueViolationError",
        "UndefinedColumnError",
    }
)
_CONNECTIVITY_NAMES = frozenset(
    {
        "gaierror",
        "OperationalError",
        "InterfaceError",
        "CannotConnectNowError",
        "ConnectionDoesNotExistError",
        "ConnectionFailureError",
        "TimeoutError",
    }
)
_CONNECTIVITY_MESSAGE_TOKENS = (
    "getaddrinfo failed",
    "could not connect",
    "connection refused",
    "name or service not known",
    "temporary failure in name resolution",
    "server closed the connection",
    "connection reset",
)
_SCHEMA_MESSAGE_TOKENS = (
    "does not exist",
    "undefinedcolumn",
    "undefined_column",
    "syntax error",
    "permission denied",
)


def is_db_connectivity_error(exc: BaseException) -> bool:
    """True for reachability / pool failures — not missing columns or bad SQL."""
    if isinstance(exc, (ConnectionError, TimeoutError, socket.gaierror)):
        return True

    # ProgrammingError / IntegrityError subclass DBAPIError — not outages.
    if isinstance(exc, DBAPIError) and not isinstance(exc, OperationalError):
        return False

    if isinstance(exc, OperationalError):
        message = str(exc).lower()
        if any(token in message for token in _SCHEMA_MESSAGE_TOKENS):
            return False
        return True

    current: BaseException | None = exc
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        name = current.__class__.__name__
        if name in _SCHEMA_OR_QUERY_NAMES:
            return False
        if name in _CONNECTIVITY_NAMES:
            return True
        if isinstance(current, OSError):
            return True
        message = str(current).lower()
        if any(token in message for token in _CONNECTIVITY_MESSAGE_TOKENS):
            return True
        current = current.__cause__ or current.__context__
    return False


def _db_error_response(exc: BaseException) -> JSONResponse:
    if is_db_connectivity_error(exc):
        logger.warning("Database connectivity error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": DB_UNAVAILABLE_DETAIL},
        )
    logger.exception("Unhandled database / SQLAlchemy error")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": INTERNAL_DETAIL},
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(socket.gaierror)
    async def gaierror_handler(
        _request: Request, exc: socket.gaierror
    ) -> JSONResponse:
        logger.warning("DNS/network error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": DB_UNAVAILABLE_DETAIL},
        )

    @app.exception_handler(OSError)
    async def os_error_handler(_request: Request, exc: OSError) -> JSONResponse:
        if is_db_connectivity_error(exc):
            logger.warning("OS/network error talking to DB: %s", exc)
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": DB_UNAVAILABLE_DETAIL},
            )
        logger.exception("Unhandled OSError")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": INTERNAL_DETAIL},
        )

    @app.exception_handler(OperationalError)
    async def operational_error_handler(
        _request: Request, exc: OperationalError
    ) -> JSONResponse:
        return _db_error_response(exc)

    @app.exception_handler(DBAPIError)
    async def dbapi_error_handler(
        _request: Request, exc: DBAPIError
    ) -> JSONResponse:
        return _db_error_response(exc)

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(
        _request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        return _db_error_response(exc)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        if is_db_connectivity_error(exc):
            logger.warning("Connectivity error: %s", exc)
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": DB_UNAVAILABLE_DETAIL},
            )
        logger.exception("Unhandled server error")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": INTERNAL_DETAIL},
        )


def http_detail_for_exception(exc: BaseException) -> tuple[int, str]:
    """Return (status_code, detail) for raising HTTPException from dependencies."""
    if is_db_connectivity_error(exc):
        return status.HTTP_503_SERVICE_UNAVAILABLE, DB_UNAVAILABLE_DETAIL
    return status.HTTP_500_INTERNAL_SERVER_ERROR, INTERNAL_DETAIL


def safe_error_payload(detail: str, *, code: int) -> dict[str, Any]:
    return {"detail": detail, "status": code}
