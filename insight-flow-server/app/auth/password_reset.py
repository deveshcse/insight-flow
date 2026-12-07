"""Forgot / reset password flows."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import repository as user_repo
from app.auth import tokens as token_repo
from app.auth.email import send_password_reset_email
from app.core.auth_user_cache import invalidate_auth_user
from app.core.config import get_settings
from app.core.security import hash_password
from app.core.token_utils import generate_opaque_token, hash_token

RESET_TOKEN_HOURS = 1
RESET_EMAIL_SENT = "Password reset instructions have been sent."
RESET_EMAIL_NOT_FOUND = "No account found with this email."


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
    except Exception as exc:  # noqa: BLE001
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
