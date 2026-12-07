from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User


async def get_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    return await session.get(User, user_id)


async def get_by_email(session: AsyncSession, email: str) -> User | None:
    result = await session.execute(
        select(User).where(User.email == email.lower().strip())
    )
    return result.scalar_one_or_none()


async def create_user(
    session: AsyncSession,
    *,
    email: str,
    password_hash: str,
    name: str | None,
    terms_accepted_version: str | None = None,
    terms_accepted_at: datetime | None = None,
) -> User:
    user = User(
        email=email.lower().strip(),
        password_hash=password_hash,
        name=name.strip() if name else None,
        terms_accepted_version=terms_accepted_version,
        terms_accepted_at=terms_accepted_at,
    )
    session.add(user)
    await session.flush()
    return user


async def update_password(
    session: AsyncSession, user: User, password_hash: str
) -> User:
    user.password_hash = password_hash
    session.add(user)
    await session.flush()
    return user


async def save_user(session: AsyncSession, user: User) -> User:
    session.add(user)
    await session.flush()
    return user
