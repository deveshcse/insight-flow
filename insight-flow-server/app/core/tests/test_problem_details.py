"""Stable problem-details envelope for API errors."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, EmailStr
from sqlalchemy.exc import DBAPIError

from app.core.errors import register_exception_handlers
from app.core.problem_details import (
    CODE_DATABASE_UNAVAILABLE,
    CODE_HTTP_ERROR,
    CODE_INTERNAL_ERROR,
    CODE_VALIDATION_ERROR,
    DETAIL_DATABASE_UNAVAILABLE,
    DETAIL_INTERNAL,
    DETAIL_VALIDATION,
    problem_body,
)


class _LoginBody(BaseModel):
    email: EmailStr
    password: str


def _app_with_handlers() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/boom-http")
    async def boom_http() -> None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    @app.get("/boom-internal")
    async def boom_internal() -> None:
        raise RuntimeError("secret stack")

    @app.post("/boom-validate")
    async def boom_validate(payload: _LoginBody) -> _LoginBody:
        return payload

    @app.get("/boom-db-schema")
    async def boom_db_schema() -> None:
        class ProgrammingError(Exception):
            pass

        raise DBAPIError(
            "SELECT 1",
            {},
            ProgrammingError("column users.product_tour_completed does not exist"),
            connection_invalidated=False,
        )

    @app.get("/boom-db-down")
    async def boom_db_down() -> None:
        raise TimeoutError("timed out talking to db")

    return app


def test_problem_body_shape() -> None:
    body = problem_body(
        status_code=503,
        detail=DETAIL_DATABASE_UNAVAILABLE,
        code=CODE_DATABASE_UNAVAILABLE,
    )
    assert body["status"] == 503
    assert body["code"] == CODE_DATABASE_UNAVAILABLE
    assert body["detail"] == DETAIL_DATABASE_UNAVAILABLE
    assert body["title"] == "Service Unavailable"
    assert body["type"].endswith(CODE_DATABASE_UNAVAILABLE)


def test_http_exception_uses_problem_envelope() -> None:
    client = TestClient(_app_with_handlers(), raise_server_exceptions=False)
    response = client.get("/boom-http")
    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["detail"] == "Not authenticated"
    assert body["status"] == 401
    assert body["code"] == CODE_HTTP_ERROR
    assert body["title"] == "Unauthorized"


def test_unhandled_error_hides_internals() -> None:
    client = TestClient(_app_with_handlers(), raise_server_exceptions=False)
    response = client.get("/boom-internal")
    assert response.status_code == 500
    body = response.json()
    assert body["detail"] == DETAIL_INTERNAL
    assert body["code"] == CODE_INTERNAL_ERROR
    assert "secret" not in str(body).lower()


def test_validation_error_envelope() -> None:
    client = TestClient(_app_with_handlers(), raise_server_exceptions=False)
    response = client.post("/boom-validate", json={"email": "bad", "password": ""})
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == CODE_VALIDATION_ERROR
    assert body["detail"] == DETAIL_VALIDATION
    assert body["status"] == 422
    assert isinstance(body.get("errors"), list)
    assert body["errors"]


def test_schema_error_is_internal_not_unavailable() -> None:
    client = TestClient(_app_with_handlers(), raise_server_exceptions=False)
    response = client.get("/boom-db-schema")
    assert response.status_code == 500
    body = response.json()
    assert body["code"] == CODE_INTERNAL_ERROR
    assert body["detail"] == DETAIL_INTERNAL


def test_connectivity_error_is_503_unavailable() -> None:
    client = TestClient(_app_with_handlers(), raise_server_exceptions=False)
    response = client.get("/boom-db-down")
    assert response.status_code == 503
    body = response.json()
    assert body["code"] == CODE_DATABASE_UNAVAILABLE
    assert body["detail"] == DETAIL_DATABASE_UNAVAILABLE
