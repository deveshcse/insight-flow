"""Account registration (includes terms acceptance stamp)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import repository as user_repo
from app.auth.schemas import TokenPairResponse
from app.auth.service import issue_token_pair
from app.core.config import get_settings
from app.core.security import hash_password


async def register(
    session: AsyncSession,
    *,
    name: str | None,
    email: str,
    password: str,
    accept_terms: bool,
) -> TokenPairResponse:
    if not accept_terms:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must accept the Terms of Service to create an account",
        )

    existing = await user_repo.get_by_email(session, email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )

    terms_version = get_settings().terms_version.strip() or "1"
    user = await user_repo.create_user(
        session,
        email=email,
        password_hash=hash_password(password),
        name=name,
        terms_accepted_version=terms_version,
        terms_accepted_at=datetime.now(UTC),
    )
    # Load server defaults (created_at / updated_at) before sync attribute access.
    await session.refresh(user)
    tokens = await issue_token_pair(session, user)
    await session.commit()
    return tokens
