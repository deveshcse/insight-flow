from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_user_cache import (
    get_cached_auth_user,
    invalidate_auth_user,
    set_cached_auth_user,
)
from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.core.token_utils import generate_opaque_token, hash_token
from app.auth import repository as user_repo
from app.auth import tokens as token_repo
from app.auth.email import send_password_reset_email
from app.auth.models import User
from app.auth.schemas import TokenPairResponse, UserPublic

RESET_TOKEN_HOURS = 1
GENERIC_CREDENTIALS = "Invalid email or password"
RESET_EMAIL_SENT = "Password reset instructions have been sent."
RESET_EMAIL_NOT_FOUND = "No account found with this email."


def _user_public(user: User) -> UserPublic:
    return UserPublic.model_validate(user)


async def get_me(session: AsyncSession, *, user_id: UUID) -> UserPublic:
    """Load profile for GET /auth/me (DB + short TTL cache)."""
    cached = get_cached_auth_user(user_id)
    if cached is not None:
        return _user_public(cached)

    user = await user_repo.get_by_id(session, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    set_cached_auth_user(user)
    return _user_public(user)


async def _issue_token_pair(session: AsyncSession, user: User) -> TokenPairResponse:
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
        user=_user_public(user),
    )


async def register(
    session: AsyncSession, *, name: str | None, email: str, password: str
) -> TokenPairResponse:
    existing = await user_repo.get_by_email(session, email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )

    user = await user_repo.create_user(
        session,
        email=email,
        password_hash=hash_password(password),
        name=name,
    )
    tokens = await _issue_token_pair(session, user)
    await session.commit()
    return tokens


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

    tokens = await _issue_token_pair(session, user)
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
    tokens = await _issue_token_pair(session, user)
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


async def forgot_password(session: AsyncSession, *, email: str) -> str:
    user = await user_repo.get_by_email(session, email)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=RESET_EMAIL_NOT_FOUND,
        )

    await token_repo.invalidate_active_password_reset_tokens(session, user.id)
    raw = generate_opaque_token()
    expires_at = datetime.now(UTC) + timedelta(hours=RESET_TOKEN_HOURS)
    await token_repo.create_password_reset_token(
        session,
        user_id=user.id,
        token_hash=hash_token(raw),
        expires_at=expires_at,
    )
    settings = get_settings()
    reset_url = f"{settings.password_reset_url_base}?token={raw}"
    try:
        await send_password_reset_email(to_email=user.email, reset_url=reset_url)
    except Exception as exc:  # noqa: BLE001 — surface as HTTP, keep generic client copy
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to send password reset email. Please try again later.",
        ) from exc
    await session.commit()
    return RESET_EMAIL_SENT


async def reset_password(
    session: AsyncSession, *, token: str, password: str
) -> str:
    row = await token_repo.get_active_password_reset_token(session, hash_token(token))
    if not row:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    user = await user_repo.get_by_id(session, row.user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    await user_repo.update_password(session, user, hash_password(password))
    await token_repo.mark_password_reset_used(session, row)
    await token_repo.revoke_all_refresh_tokens(session, user.id)
    await session.commit()
    invalidate_auth_user(user.id)
    return "Password updated. Please log in again."
