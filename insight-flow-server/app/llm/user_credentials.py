"""Load decrypted user BYOK credentials for a request."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.llm.providers import normalize_provider
from app.settings import service as llm_credential_service


async def resolve_user_llm_credentials(
    session: AsyncSession,
    *,
    user_id: UUID,
    provider: str | None,
) -> tuple[str | None, dict[str, str], dict[str, tuple[str, dict[str, str]]]]:
    """
    Return (primary_api_key, primary_extras, by_provider).

    `by_provider` always includes the chat provider when stored, and Google when
    stored (for embeddings), so request-scoped resolution can pick per provider.
    """
    settings = get_settings()
    chosen = normalize_provider(
        provider or settings.default_llm_provider or "google"
    )
    by_provider: dict[str, tuple[str, dict[str, str]]] = {}

    for name in {chosen, "google"}:
        stored = await llm_credential_service.load_decrypted_credential(
            session, user_id=user_id, provider=name
        )
        if stored is not None:
            by_provider[name] = stored

    if chosen in by_provider:
        api_key, extras = by_provider[chosen]
        return api_key, extras, by_provider
    return None, {}, by_provider
