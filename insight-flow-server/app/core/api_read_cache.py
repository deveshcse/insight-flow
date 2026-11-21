"""User-scoped API read cache for DB-backed list/detail responses."""

from __future__ import annotations

from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel

from app.core.config import get_settings
from app.core.ttl_memory_cache import TtlMemoryCache

T = TypeVar("T", bound=BaseModel)

NS_DOCUMENTS = "documents"
NS_CONVERSATIONS = "conversations"
NS_REPORTS = "reports"
NS_LLM_CREDENTIALS = "llm_credentials"
NS_LLM_PROVIDERS = "llm_providers"

_store: TtlMemoryCache | None = None


def _cache() -> TtlMemoryCache:
    global _store
    if _store is None:
        settings = get_settings()
        _store = TtlMemoryCache(max_entries=settings.api_read_cache_max_entries)
    return _store


def _is_enabled() -> bool:
    return bool(get_settings().api_read_cache_enabled)


def _ttl_seconds() -> float:
    return float(get_settings().api_read_cache_ttl_seconds)


def _list_key(namespace: str, user_id: UUID) -> str:
    return f"{namespace}:list:{user_id}"


def _detail_key(namespace: str, user_id: UUID, resource_id: UUID) -> str:
    return f"{namespace}:detail:{user_id}:{resource_id}"


def get_model_list(
    namespace: str, user_id: UUID, model_type: type[T]
) -> list[T] | None:
    if not _is_enabled():
        return None
    raw = _cache().get(_list_key(namespace, user_id))
    if not isinstance(raw, list):
        return None
    return [model_type.model_validate(item) for item in raw]


def set_model_list(
    namespace: str, user_id: UUID, items: list[BaseModel]
) -> None:
    if not _is_enabled():
        return
    _cache().set(
        _list_key(namespace, user_id),
        [item.model_dump(mode="json") for item in items],
        ttl_seconds=_ttl_seconds(),
    )


def get_model(
    namespace: str, user_id: UUID, resource_id: UUID, model_type: type[T]
) -> T | None:
    if not _is_enabled():
        return None
    raw = _cache().get(_detail_key(namespace, user_id, resource_id))
    if raw is None:
        return None
    return model_type.model_validate(raw)


def set_model(
    namespace: str, user_id: UUID, resource_id: UUID, item: BaseModel
) -> None:
    if not _is_enabled():
        return
    _cache().set(
        _detail_key(namespace, user_id, resource_id),
        item.model_dump(mode="json"),
        ttl_seconds=_ttl_seconds(),
    )


def get_json(namespace: str, user_id: UUID) -> object | None:
    if not _is_enabled():
        return None
    return _cache().get(_list_key(namespace, user_id))


def set_json(namespace: str, user_id: UUID, value: object) -> None:
    if not _is_enabled():
        return
    _cache().set(
        _list_key(namespace, user_id),
        value,
        ttl_seconds=_ttl_seconds(),
    )


def invalidate_user_namespace(
    namespace: str,
    user_id: UUID,
    *,
    resource_id: UUID | None = None,
) -> None:
    """Drop the user list entry and one or all detail entries."""
    if not _is_enabled():
        return
    cache = _cache()
    cache.delete(_list_key(namespace, user_id))
    if resource_id is not None:
        cache.delete(_detail_key(namespace, user_id, resource_id))
    else:
        cache.delete_prefix(f"{namespace}:detail:{user_id}:")


def invalidate_documents(
    user_id: UUID, *, document_id: UUID | None = None
) -> None:
    invalidate_user_namespace(
        NS_DOCUMENTS, user_id, resource_id=document_id
    )


def invalidate_conversations(
    user_id: UUID, *, conversation_id: UUID | None = None
) -> None:
    invalidate_user_namespace(
        NS_CONVERSATIONS, user_id, resource_id=conversation_id
    )


def invalidate_reports(
    user_id: UUID, *, report_id: UUID | None = None
) -> None:
    invalidate_user_namespace(NS_REPORTS, user_id, resource_id=report_id)


def invalidate_llm_credentials(user_id: UUID) -> None:
    invalidate_user_namespace(NS_LLM_CREDENTIALS, user_id)
    invalidate_user_namespace(NS_LLM_PROVIDERS, user_id)
