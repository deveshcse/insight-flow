"""Load decrypted user BYOK credentials for a request."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.llm.providers import normalize_provider
from app.services import llm_credential_service


async def resolve_user_llm_credentials(
    session: AsyncSession,
    *,
    user_id: UUID,
    provider: str | None,
) -> tuple[str | None, dict[str, str]]:
    """Return (api_key, extras) preferring user BYOK for the chosen provider."""
    settings = get_settings()
    chosen = normalize_provider(
        provider or settings.default_llm_provider or "google"
    )
    stored = await llm_credential_service.load_decrypted_credential(
        session, user_id=user_id, provider=chosen
    )
    if stored is None:
        return None, {}
    return stored[0], stored[1]
