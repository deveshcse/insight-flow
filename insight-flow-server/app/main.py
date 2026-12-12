from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.admin.router import router as admin_router
from app.analysis.router import router as analysis_router
from app.analysis.share_router import router as analysis_share_router
from app.auth.router import router as auth_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging_setup import configure_logging
from app.data_sources.poller import start_schedule_poller
from app.data_sources.router import router as data_sources_router
from app.documents.router import router as documents_router
from app.feedback.router import router as feedback_router
from app.health.router import router as health_router
from app.observability import apply_langsmith_env
from app.reports.router import router as reports_router
from app.settings.router import router as settings_router

settings = get_settings()
configure_logging(settings)
apply_langsmith_env()

# All routes live under /api so local, Docker, and hosted deploys share one path.
API_PREFIX = "/api"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    task, stop_event = start_schedule_poller()
    try:
        yield
    finally:
        stop_event.set()
        await task


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
    docs_url=f"{API_PREFIX}/docs",
    redoc_url=f"{API_PREFIX}/redoc",
    openapi_url=f"{API_PREFIX}/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

api_router = APIRouter(prefix=API_PREFIX)
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(admin_router)
api_router.include_router(documents_router)
api_router.include_router(data_sources_router)
api_router.include_router(analysis_router)
api_router.include_router(analysis_share_router)
api_router.include_router(reports_router)
api_router.include_router(feedback_router)
api_router.include_router(settings_router)


@api_router.get("/")
async def api_root() -> dict:
    return {
        "message": f"{settings.app_name} API",
        "docs": f"{API_PREFIX}/docs",
        "health": f"{API_PREFIX}/health",
        "auth": f"{API_PREFIX}/auth",
        "admin": f"{API_PREFIX}/admin",
        "documents": f"{API_PREFIX}/documents",
        "data_sources": f"{API_PREFIX}/data-sources",
        "analysis": f"{API_PREFIX}/analysis",
        "reports": f"{API_PREFIX}/reports",
        "feedback": f"{API_PREFIX}/feedback",
        "settings": f"{API_PREFIX}/settings/llm-credentials",
    }


app.include_router(api_router)


@app.get("/")
async def root() -> dict:
    return await api_root()
