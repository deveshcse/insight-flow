from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.llm_credential import UserLlmCredential


async def list_for_user(
    session: AsyncSession, *, user_id: UUID
) -> list[UserLlmCredential]:
    result = await session.execute(
        select(UserLlmCredential).where(UserLlmCredential.user_id == user_id)
    )
    return list(result.scalars().all())


async def get_for_user_provider(
    session: AsyncSession, *, user_id: UUID, provider: str
) -> UserLlmCredential | None:
    result = await session.execute(
        select(UserLlmCredential).where(
            UserLlmCredential.user_id == user_id,
            UserLlmCredential.provider == provider,
        )
    )
    return result.scalar_one_or_none()


async def upsert(
    session: AsyncSession,
    *,
    user_id: UUID,
    provider: str,
    api_key_ciphertext: str,
    extras_ciphertext: str | None,
    key_last4: str,
) -> UserLlmCredential:
    row = await get_for_user_provider(session, user_id=user_id, provider=provider)
    if row is None:
        row = UserLlmCredential(
            user_id=user_id,
            provider=provider,
            api_key_ciphertext=api_key_ciphertext,
            extras_ciphertext=extras_ciphertext,
            key_last4=key_last4,
        )
        session.add(row)
    else:
        row.api_key_ciphertext = api_key_ciphertext
        row.extras_ciphertext = extras_ciphertext
        row.key_last4 = key_last4
        session.add(row)
    await session.flush()
    return row


async def delete_for_user_provider(
    session: AsyncSession, *, user_id: UUID, provider: str
) -> bool:
    row = await get_for_user_provider(session, user_id=user_id, provider=provider)
    if row is None:
        return False
    await session.delete(row)
    await session.flush()
    return True
