from collections.abc import AsyncGenerator

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

_settings = get_settings()

engine = None
AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None

if _settings.resolved_database_url:
    engine = create_async_engine(
        _settings.sqlalchemy_database_url,
        pool_pre_ping=True,
        echo=False,
    )
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    if AsyncSessionLocal is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Database is not configured. Set DB_* vars or DATABASE_URL "
                "in the repo-root .env."
            ),
        )
    # Do not wrap `yield` in try/except — that would catch endpoint exceptions.
    # Connectivity failures surface on first query and are handled in
    # dependencies / global exception handlers.
    async with AsyncSessionLocal() as session:
        yield session
