from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analysis, auth, documents, health, llm_credentials, reports
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging_setup import configure_logging
from app.observability import apply_langsmith_env

settings = get_settings()
configure_logging(settings)
apply_langsmith_env()

# Public path on Vercel is /api/* (see root vercel.json). Local uv/Docker use the
# same /api prefix so NEXT_PUBLIC_API_URL stays consistent.
API_PREFIX = "/api"

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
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
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(documents.router)
api_router.include_router(analysis.router)
api_router.include_router(reports.router)
api_router.include_router(llm_credentials.router)


@api_router.get("/")
async def api_root() -> dict:
    return {
        "message": f"{settings.app_name} API",
        "docs": f"{API_PREFIX}/docs",
        "health": f"{API_PREFIX}/health",
        "auth": f"{API_PREFIX}/auth",
        "documents": f"{API_PREFIX}/documents",
        "analysis": f"{API_PREFIX}/analysis",
        "reports": f"{API_PREFIX}/reports",
        "settings": f"{API_PREFIX}/settings/llm-credentials",
    }


app.include_router(api_router)


@app.get("/")
async def root() -> dict:
    return await api_root()
