from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import repository as user_repo
from app.auth import tokens as token_repo
from app.auth.models import User
from app.auth.schemas import TokenPairResponse, UserPublic
from app.auth.user_public import to_user_public
from app.core.auth_user_cache import get_cached_auth_user, set_cached_auth_user
from app.core.config import get_settings
from app.core.security import create_access_token, verify_password
from app.core.token_utils import generate_opaque_token, hash_token

GENERIC_CREDENTIALS = "Invalid email or password"


async def get_me(session: AsyncSession, *, user_id: UUID) -> UserPublic:
    """Load profile for GET /auth/me (DB + short TTL cache)."""
    cached = get_cached_auth_user(user_id)
    if cached is not None:
        return to_user_public(cached)

    user = await user_repo.get_by_id(session, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    set_cached_auth_user(user)
    return to_user_public(user)


async def issue_token_pair(session: AsyncSession, user: User) -> TokenPairResponse:
    settings = get_settings()
    refresh_raw = generate_opaque_token()
    expires_at = datetime.now(UTC) + timedelta(
        days=settings.jwt_refresh_token_expire_days
    )
    await token_repo.create_refresh_token(
        session,
        user_id=user.id,
        token_hash=hash_token(refresh_raw),
        expires_at=expires_at,
    )
    access = create_access_token(
        user_id=user.id,
        email=user.email,
        name=user.name,
        is_admin=bool(user.is_admin),
    )
    set_cached_auth_user(user)
    return TokenPairResponse(
        access_token=access,
        refresh_token=refresh_raw,
        user=to_user_public(user),
    )


async def login(
    session: AsyncSession, *, email: str, password: str
) -> TokenPairResponse:
    user = await user_repo.get_by_email(session, email)
    if (
        not user
        or not user.is_active
        or not verify_password(user.password_hash, password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_CREDENTIALS
        )

    tokens = await issue_token_pair(session, user)
    await session.commit()
    return tokens


async def refresh(session: AsyncSession, *, refresh_token: str) -> TokenPairResponse:
    row = await token_repo.get_active_refresh_token(session, hash_token(refresh_token))
    if not row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        )

    user = await user_repo.get_by_id(session, row.user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        )

    await token_repo.revoke_refresh_token(session, row)
    tokens = await issue_token_pair(session, user)
    await session.commit()
    return tokens


async def logout(
    session: AsyncSession, *, user: User | None, refresh_token: str | None
) -> None:
    if refresh_token:
        row = await token_repo.get_active_refresh_token(
            session, hash_token(refresh_token)
        )
        if row and (user is None or row.user_id == user.id):
            await token_repo.revoke_refresh_token(session, row)
    elif user is not None:
        await token_repo.revoke_all_refresh_tokens(session, user.id)
    await session.commit()
