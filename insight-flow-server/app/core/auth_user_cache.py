"""Short-TTL cache for get_current_user DB lookups."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from app.auth.models import User
from app.core.config import get_settings
from app.core.ttl_memory_cache import TtlMemoryCache

_auth_store: TtlMemoryCache | None = None


def _store() -> TtlMemoryCache:
    global _auth_store
    if _auth_store is None:
        settings = get_settings()
        _auth_store = TtlMemoryCache(
            max_entries=settings.api_read_cache_max_entries
        )
    return _auth_store


def _is_enabled() -> bool:
    return bool(get_settings().api_read_cache_enabled)


def _ttl_seconds() -> float:
    return float(get_settings().auth_user_cache_ttl_seconds)


def _key(user_id: UUID) -> str:
    return f"auth_user:{user_id}"


def snapshot_auth_user(user: User) -> dict[str, Any]:
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "is_active": bool(user.is_active),
        "is_admin": bool(user.is_admin),
        "product_tour_completed": bool(user.product_tour_completed),
        "terms_accepted_version": user.terms_accepted_version,
        "terms_accepted_at": (
            user.terms_accepted_at.isoformat() if user.terms_accepted_at else None
        ),
        "created_at": user.created_at.isoformat(),
        "updated_at": user.updated_at.isoformat(),
    }


def user_from_auth_snapshot(snapshot: dict[str, Any]) -> User:
    """Build a detached User for request authz (no DB round-trip)."""
    terms_at = snapshot.get("terms_accepted_at")
    return User(
        id=UUID(str(snapshot["id"])),
        email=str(snapshot["email"]),
        name=snapshot.get("name"),
        password_hash="",
        is_active=bool(snapshot.get("is_active")),
        is_admin=bool(snapshot.get("is_admin")),
        product_tour_completed=bool(snapshot.get("product_tour_completed")),
        terms_accepted_version=snapshot.get("terms_accepted_version"),
        terms_accepted_at=(
            datetime.fromisoformat(str(terms_at)) if terms_at else None
        ),
        created_at=datetime.fromisoformat(str(snapshot["created_at"])),
        updated_at=datetime.fromisoformat(str(snapshot["updated_at"])),
    )


def get_cached_auth_user(user_id: UUID) -> User | None:
    if not _is_enabled():
        return None
    raw = _store().get(_key(user_id))
    if not isinstance(raw, dict):
        return None
    try:
        user = user_from_auth_snapshot(raw)
    except (KeyError, TypeError, ValueError):
        return None
    if not user.is_active:
        return None
    return user


def set_cached_auth_user(user: User) -> None:
    if not _is_enabled() or not user.is_active:
        return
    _store().set(
        _key(user.id),
        snapshot_auth_user(user),
        ttl_seconds=_ttl_seconds(),
    )


def invalidate_auth_user(user_id: UUID) -> None:
    _store().delete(_key(user_id))
