from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

_settings = get_settings()

engine = None
AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None

if _settings.database_url:
    engine = create_async_engine(
        _settings.sqlalchemy_database_url,
        pool_pre_ping=True,
        echo=_settings.debug,
    )
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    if AsyncSessionLocal is None:
        raise RuntimeError(
            "DATABASE_URL is not configured. Add it to the repo-root .env file."
        )
    async with AsyncSessionLocal() as session:
        yield session
