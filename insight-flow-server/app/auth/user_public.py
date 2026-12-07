"""Build UserPublic including computed terms fields from Settings."""

from __future__ import annotations

from app.auth.models import User
from app.auth.schemas import UserPublic
from app.core.config import get_settings


def to_user_public(user: User) -> UserPublic:
    current = get_settings().terms_version.strip() or "1"
    accepted = user.terms_accepted_version
    return UserPublic(
        id=user.id,
        email=user.email,
        name=user.name,
        is_admin=bool(user.is_admin),
        product_tour_completed=bool(user.product_tour_completed),
        terms_accepted_version=accepted,
        terms_accepted_at=user.terms_accepted_at,
        terms_current_version=current,
        needs_terms_acceptance=accepted != current,
        created_at=user.created_at,
    )
