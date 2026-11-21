from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analysis, auth, documents, health, llm_credentials, reports
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging_setup import configure_logging
from app.observability import apply_langsmith_env

settings = get_settings()
configure_logging(settings)
apply_langsmith_env()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(analysis.router)
app.include_router(reports.router)
app.include_router(llm_credentials.router)


@app.get("/")
async def root() -> dict:
    return {
        "message": f"{settings.app_name} API",
        "docs": "/docs",
        "health": "/health",
        "auth": "/auth",
        "documents": "/documents",
        "analysis": "/analysis",
        "reports": "/reports",
        "settings": "/settings/llm-credentials",
    }
