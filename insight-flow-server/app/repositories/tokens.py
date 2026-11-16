from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset import PasswordResetToken
from app.models.refresh_token import RefreshToken


async def create_refresh_token(
    session: AsyncSession,
    *,
    user_id: UUID,
    token_hash: str,
    expires_at: datetime,
) -> RefreshToken:
    row = RefreshToken(
        user_id=user_id, token_hash=token_hash, expires_at=expires_at
    )
    session.add(row)
    await session.flush()
    return row


async def get_active_refresh_token(
    session: AsyncSession, token_hash: str
) -> RefreshToken | None:
    now = datetime.now(UTC)
    result = await session.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
    )
    return result.scalar_one_or_none()


async def revoke_refresh_token(session: AsyncSession, token: RefreshToken) -> None:
    token.revoked_at = datetime.now(UTC)
    session.add(token)
    await session.flush()


async def revoke_all_refresh_tokens(session: AsyncSession, user_id: UUID) -> None:
    now = datetime.now(UTC)
    await session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


async def create_password_reset_token(
    session: AsyncSession,
    *,
    user_id: UUID,
    token_hash: str,
    expires_at: datetime,
) -> PasswordResetToken:
    row = PasswordResetToken(
        user_id=user_id, token_hash=token_hash, expires_at=expires_at
    )
    session.add(row)
    await session.flush()
    return row


async def invalidate_active_password_reset_tokens(
    session: AsyncSession, user_id: UUID
) -> None:
    now = datetime.now(UTC)
    await session.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )


async def get_active_password_reset_token(
    session: AsyncSession, token_hash: str
) -> PasswordResetToken | None:
    now = datetime.now(UTC)
    result = await session.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
    )
    return result.scalar_one_or_none()


async def mark_password_reset_used(
    session: AsyncSession, token: PasswordResetToken
) -> None:
    token.used_at = datetime.now(UTC)
    session.add(token)
    await session.flush()
