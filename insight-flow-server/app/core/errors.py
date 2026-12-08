"""Register FastAPI exception handlers that emit a single problem-details shape."""

from __future__ import annotations

import logging
import socket

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.db_connectivity import is_db_connectivity_error
from app.core.problem_details import (
    CODE_DATABASE_NOT_CONFIGURED,
    CODE_DATABASE_UNAVAILABLE,
    CODE_INTERNAL_ERROR,
    CODE_VALIDATION_ERROR,
    DETAIL_DATABASE_NOT_CONFIGURED,
    DETAIL_DATABASE_UNAVAILABLE,
    DETAIL_INTERNAL,
    DETAIL_VALIDATION,
    default_code_for_status,
    detail_from_http_exception_payload,
    problem_response,
)

logger = logging.getLogger(__name__)

# Back-compat aliases used by older imports / docs snippets.
DB_UNAVAILABLE_DETAIL = DETAIL_DATABASE_UNAVAILABLE
INTERNAL_DETAIL = DETAIL_INTERNAL


def _map_infra_exception(exc: BaseException) -> JSONResponse:
    if is_db_connectivity_error(exc):
        logger.warning("Database connectivity error: %s", exc)
        return problem_response(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=DETAIL_DATABASE_UNAVAILABLE,
            code=CODE_DATABASE_UNAVAILABLE,
        )
    logger.exception("Unhandled server error")
    return problem_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=DETAIL_INTERNAL,
        code=CODE_INTERNAL_ERROR,
    )


def _validation_errors(exc: RequestValidationError) -> list[dict]:
    items: list[dict] = []
    for err in exc.errors():
        loc = err.get("loc") or ()
        items.append(
            {
                "loc": [str(part) for part in loc],
                "msg": str(err.get("msg") or "Invalid value"),
                "type": str(err.get("type") or "value_error"),
            }
        )
    return items


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = detail_from_http_exception_payload(exc.detail)
        code = default_code_for_status(exc.status_code)
        if detail == DETAIL_DATABASE_NOT_CONFIGURED:
            code = CODE_DATABASE_NOT_CONFIGURED
        return problem_response(
            status_code=exc.status_code,
            detail=detail,
            code=code,
            headers=dict(exc.headers) if exc.headers else None,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return problem_response(
            status_code=422,
            detail=DETAIL_VALIDATION,
            code=CODE_VALIDATION_ERROR,
            errors=_validation_errors(exc),
        )

    @app.exception_handler(socket.gaierror)
    async def gaierror_handler(
        _request: Request, exc: socket.gaierror
    ) -> JSONResponse:
        return _map_infra_exception(exc)

    @app.exception_handler(OSError)
    async def os_error_handler(_request: Request, exc: OSError) -> JSONResponse:
        return _map_infra_exception(exc)

    @app.exception_handler(OperationalError)
    async def operational_error_handler(
        _request: Request, exc: OperationalError
    ) -> JSONResponse:
        return _map_infra_exception(exc)

    @app.exception_handler(DBAPIError)
    async def dbapi_error_handler(
        _request: Request, exc: DBAPIError
    ) -> JSONResponse:
        return _map_infra_exception(exc)

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(
        _request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        return _map_infra_exception(exc)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        return _map_infra_exception(exc)


def http_detail_for_exception(exc: BaseException) -> tuple[int, str]:
    """Return (status_code, detail) for raising HTTPException from dependencies."""
    if is_db_connectivity_error(exc):
        return status.HTTP_503_SERVICE_UNAVAILABLE, DETAIL_DATABASE_UNAVAILABLE
    return status.HTTP_500_INTERNAL_SERVER_ERROR, DETAIL_INTERNAL


def safe_error_payload(detail: str, *, code: int) -> dict:
    """Build the standard problem body (legacy helper name kept for callers)."""
    from app.core.problem_details import problem_body

    return problem_body(status_code=code, detail=detail)
