"""Classify DB exceptions as connectivity failures vs schema/query bugs."""

from __future__ import annotations

import socket

from sqlalchemy.exc import DBAPIError, OperationalError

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
