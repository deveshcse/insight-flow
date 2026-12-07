"""User preference mutations (product tour + terms acceptance)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import repository as user_repo
from app.auth import tokens as token_repo
from app.auth.schemas import UserPreferencesUpdate, UserPublic
from app.auth.user_public import to_user_public
from app.core.auth_user_cache import invalidate_auth_user, set_cached_auth_user
from app.core.config import get_settings


async def update_preferences(
    session: AsyncSession,
    *,
    user_id: UUID,
    body: UserPreferencesUpdate,
) -> UserPublic:
    if (
        body.product_tour_completed is None
        and body.terms_action is None
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No preference fields to update",
        )

    user = await user_repo.get_by_id(session, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    if body.product_tour_completed is not None:
        user.product_tour_completed = body.product_tour_completed

    if body.terms_action == "accept":
        current = get_settings().terms_version.strip() or "1"
        user.terms_accepted_version = current
        user.terms_accepted_at = datetime.now(UTC)
    elif body.terms_action == "reject":
        user.terms_accepted_version = None
        user.terms_accepted_at = None
        await token_repo.revoke_all_refresh_tokens(session, user.id)

    await user_repo.save_user(session, user)
    await session.commit()
    invalidate_auth_user(user.id)
    set_cached_auth_user(user)
    return to_user_public(user)
