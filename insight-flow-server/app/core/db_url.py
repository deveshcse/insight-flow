"""Postgres URL helpers (Supabase pooler vs direct)."""

from __future__ import annotations

from urllib.parse import quote_plus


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
    """Supabase transaction pooler (PgBouncer) — no prepared-statement cache."""
    u = url.lower()
    return ":6543" in u or "pooler.supabase.com" in u or "pgbouncer=true" in u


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
    return url.replace("sslmode=", "ssl=")
