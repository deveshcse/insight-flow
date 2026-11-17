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


def is_db_connectivity_error(exc: BaseException) -> bool:
    if isinstance(exc, (OperationalError, DBAPIError, ConnectionError, TimeoutError)):
        return True
    if isinstance(exc, OSError):
        return True
    if isinstance(exc, socket.gaierror):
        return True

    # Walk causes (asyncpg / greenlet often wrap the root OSError).
    current: BaseException | None = exc
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        name = current.__class__.__name__
        if name in {
            "gaierror",
            "OperationalError",
            "InterfaceError",
            "CannotConnectNowError",
            "ConnectionDoesNotExistError",
            "ConnectionFailureError",
            "TimeoutError",
        }:
            return True
        message = str(current).lower()
        if any(
            token in message
            for token in (
                "getaddrinfo failed",
                "could not connect",
                "connection refused",
                "name or service not known",
                "temporary failure in name resolution",
                "server closed the connection",
                "connection reset",
            )
        ):
            return True
        current = current.__cause__ or current.__context__
    return False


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
        logger.warning("Database operational error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": DB_UNAVAILABLE_DETAIL},
        )

    @app.exception_handler(DBAPIError)
    async def dbapi_error_handler(
        _request: Request, exc: DBAPIError
    ) -> JSONResponse:
        logger.warning("Database API error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": DB_UNAVAILABLE_DETAIL},
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(
        _request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        if is_db_connectivity_error(exc):
            logger.warning("SQLAlchemy connectivity error: %s", exc)
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": DB_UNAVAILABLE_DETAIL},
            )
        logger.exception("Unhandled SQLAlchemy error")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": INTERNAL_DETAIL},
        )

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
