"""Postgres URL helpers (Neon / PgBouncer pooler vs direct)."""

from __future__ import annotations

import re
from urllib.parse import quote_plus

_POOLER_HOST_RE = re.compile(r"-pooler\.", re.IGNORECASE)


def build_database_url(
    *,
    user: str,
    password: str,
    host: str,
    port: int,
    name: str,
) -> str:
    if not (user and password and host and name):
        return ""
    return (
        f"postgresql://{user}:{quote_plus(password)}"
        f"@{host}:{port}/{name}?sslmode=require"
    )


def uses_transaction_pooler(url: str) -> bool:
    """PgBouncer transaction pooler — no prepared-statement cache."""
    u = url.lower()
    return (
        ":6543" in u
        or "-pooler." in u
        or "pooler.supabase.com" in u
        or "pgbouncer=true" in u
    )


def to_direct_database_url(url: str) -> str:
    """Map a pooled URL to a direct one when the rewrite is unambiguous.

    Neon: strip ``-pooler`` from the hostname.
    Legacy Supabase-style: ``:6543`` → ``:5432``.
    """
    if not url.strip():
        return ""
    if _POOLER_HOST_RE.search(url):
        return _POOLER_HOST_RE.sub(".", url, count=1)
    if ":6543" in url:
        return url.replace(":6543", ":5432", 1)
    return url


def to_psycopg_url(url: str) -> str:
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url:
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def to_asyncpg_url(url: str) -> str:
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    # asyncpg uses `ssl=`; Neon’s `channel_binding` is not a valid asyncpg kwarg.
    url = url.replace("sslmode=", "ssl=")
    url = re.sub(r"[&?]channel_binding=[^&]*", "", url)
    url = url.replace("?&", "?").rstrip("?&")
    return url
