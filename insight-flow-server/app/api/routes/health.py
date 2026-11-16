from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import engine

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    settings = get_settings()
    db_status = "not_configured"

    if engine is not None:
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            db_status = "ok"
        except Exception as exc:  # noqa: BLE001 — surface status only
            db_status = f"error: {exc.__class__.__name__}"

    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
        "database": db_status,
    }
