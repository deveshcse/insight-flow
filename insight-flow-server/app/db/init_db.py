"""Create auth tables. Run: uv run python -m app.db.init_db"""

import asyncio

from app.db.base import Base
from app.db.session import engine
from app.models import PasswordResetToken, RefreshToken, User  # noqa: F401


async def init_models() -> None:
    if engine is None:
        raise RuntimeError("Database engine is not configured")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Auth tables ready: users, refresh_tokens, password_reset_tokens")


if __name__ == "__main__":
    asyncio.run(init_models())
