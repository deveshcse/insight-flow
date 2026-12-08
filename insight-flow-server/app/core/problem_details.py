"""RFC 9457–style problem details for consistent API error responses.

Every error body includes at least: type, title, status, detail, code.
``detail`` stays a human-readable string so existing clients/toasts keep working.
"""

from __future__ import annotations

from typing import Any

from fastapi import status
from fastapi.responses import JSONResponse

PROBLEM_MEDIA_TYPE = "application/problem+json"
PROBLEM_TYPE_PREFIX = "urn:insightflow:problem:"

# Stable machine codes (clients may branch on these; humans use detail/title).
CODE_ABOUT_BLANK = "about_blank"
CODE_VALIDATION_ERROR = "validation_error"
CODE_HTTP_ERROR = "http_error"
CODE_DATABASE_UNAVAILABLE = "database_unavailable"
CODE_DATABASE_NOT_CONFIGURED = "database_not_configured"
CODE_INTERNAL_ERROR = "internal_error"

DETAIL_DATABASE_UNAVAILABLE = (
    "Database is temporarily unavailable. Check your connection and try again."
)
DETAIL_INTERNAL = "Something went wrong. Please try again."
DETAIL_VALIDATION = "One or more fields are invalid."
DETAIL_DATABASE_NOT_CONFIGURED = (
    "Database is not configured. Set DATABASE_URL in the server environment."
)

_STATUS_TITLES: dict[int, str] = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    409: "Conflict",
    422: "Unprocessable Entity",
    429: "Too Many Requests",
    500: "Internal Server Error",
    502: "Bad Gateway",
    503: "Service Unavailable",
}


def problem_type_uri(code: str) -> str:
    if code in {CODE_ABOUT_BLANK, ""}:
        return "about:blank"
    return f"{PROBLEM_TYPE_PREFIX}{code}"


def title_for_status(status_code: int) -> str:
    return _STATUS_TITLES.get(status_code, "Error")


def default_code_for_status(status_code: int) -> str:
    if status_code == 422:
        return CODE_VALIDATION_ERROR
    if status_code == status.HTTP_503_SERVICE_UNAVAILABLE:
        return CODE_DATABASE_UNAVAILABLE
    if status_code >= 500:
        return CODE_INTERNAL_ERROR
    return CODE_HTTP_ERROR


def problem_body(
    *,
    status_code: int,
    detail: str,
    code: str | None = None,
    title: str | None = None,
    errors: list[dict[str, Any]] | None = None,
    extensions: dict[str, Any] | None = None,
) -> dict[str, Any]:
    resolved_code = code or default_code_for_status(status_code)
    body: dict[str, Any] = {
        "type": problem_type_uri(resolved_code),
        "title": title or title_for_status(status_code),
        "status": status_code,
        "detail": detail,
        "code": resolved_code,
    }
    if errors:
        body["errors"] = errors
    if extensions:
        for key, value in extensions.items():
            if key not in body:
                body[key] = value
    return body


def problem_response(
    *,
    status_code: int,
    detail: str,
    code: str | None = None,
    title: str | None = None,
    errors: list[dict[str, Any]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=problem_body(
            status_code=status_code,
            detail=detail,
            code=code,
            title=title,
            errors=errors,
        ),
        media_type=PROBLEM_MEDIA_TYPE,
        headers=headers,
    )


def detail_from_http_exception_payload(detail: Any) -> str:
    """Normalize FastAPI/Starlette ``detail`` (str | list | dict) to one string."""
    if isinstance(detail, str) and detail.strip():
        return detail.strip()
    if isinstance(detail, list) and detail:
        parts: list[str] = []
        for item in detail:
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
            elif isinstance(item, dict):
                msg = item.get("msg")
                if isinstance(msg, str) and msg.strip():
                    parts.append(msg.strip())
        if parts:
            return "; ".join(parts)
    if isinstance(detail, dict):
        msg = detail.get("msg") or detail.get("detail") or detail.get("message")
        if isinstance(msg, str) and msg.strip():
            return msg.strip()
    return DETAIL_INTERNAL
