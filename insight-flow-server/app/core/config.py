from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.db_url import (
    build_database_url,
    to_asyncpg_url,
    to_psycopg_url,
    uses_transaction_pooler,
)

# Repo root: insight-flow/ (parent of insight-flow-server/)
REPO_ROOT = Path(__file__).resolve().parents[3]
SERVER_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(
            REPO_ROOT / ".env",
            SERVER_ROOT / ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="InsightFlow AI", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")

    api_host: str = Field(default="127.0.0.1", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        alias="CORS_ORIGINS",
    )

    jwt_secret: str = Field(default="", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=15, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    jwt_refresh_token_expire_days: int = Field(
        default=14, alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS"
    )

    resend_api_key: str = Field(default="", alias="RESEND_API_KEY")
    email_from: str = Field(default="", alias="EMAIL_FROM")
    password_reset_url_base: str = Field(
        default="http://localhost:3000/reset-password",
        alias="PASSWORD_RESET_URL_BASE",
    )

    # Split DB vars allow raw special characters in the password (e.g. @).
    db_user: str = Field(default="", alias="DB_USER")
    db_password: str = Field(default="", alias="DB_PASSWORD")
    db_host: str = Field(default="", alias="DB_HOST")
    db_port: int = Field(default=5432, alias="DB_PORT")
    db_name: str = Field(default="", alias="DB_NAME")

    database_url: str = Field(default="", alias="DATABASE_URL")
    database_url_direct: str = Field(default="", alias="DATABASE_URL_DIRECT")

    supabase_url: str = Field(default="", alias="SUPABASE_URL")
    next_public_supabase_url: str = Field(
        default="", alias="NEXT_PUBLIC_SUPABASE_URL"
    )
    supabase_secret_key: str = Field(default="", alias="SUPABASE_SECRET_KEY")
    # Legacy fallback name (prefer SUPABASE_SECRET_KEY)
    supabase_service_role_key: str = Field(
        default="", alias="SUPABASE_SERVICE_ROLE_KEY"
    )
    supabase_storage_bucket: str = Field(
        default="documents", alias="SUPABASE_STORAGE_BUCKET"
    )
    max_upload_size_mb: int = Field(default=25, alias="MAX_UPLOAD_SIZE_MB")

    @property
    def resolved_supabase_url(self) -> str:
        return (self.supabase_url or self.next_public_supabase_url).strip()

    @property
    def resolved_supabase_secret_key(self) -> str:
        return (self.supabase_secret_key or self.supabase_service_role_key).strip()

    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    mistral_api_key: str = Field(default="", alias="MISTRAL_API_KEY")
    # Fernet key or any secret string; falls back to JWT_SECRET in local dev.
    credentials_encryption_key: str = Field(
        default="", alias="CREDENTIALS_ENCRYPTION_KEY"
    )
    default_llm_provider: str = Field(default="google", alias="DEFAULT_LLM_PROVIDER")
    default_llm_model: str = Field(
        default="gemini-3.1-flash-lite", alias="DEFAULT_LLM_MODEL"
    )
    embedding_model: str = Field(
        default="models/gemini-embedding-001", alias="EMBEDDING_MODEL"
    )
    # Must match document_chunks.embedding Vector(n) + alembic migration.
    embedding_dimensions: int = Field(default=768, alias="EMBEDDING_DIMENSIONS")
    pdf_rag_top_k: int = Field(default=8, alias="PDF_RAG_TOP_K")
    # Cosine score at/above this auto-rejects without an LLM judge.
    # Borderline neighbors below this still go through a same-question judge.
    question_similarity_threshold: float = Field(
        default=0.975, alias="QUESTION_SIMILARITY_THRESHOLD"
    )

    # LangGraph short-term memory: "postgres" (preferred) or "memory".
    langgraph_checkpoint: str = Field(
        default="postgres", alias="LANGGRAPH_CHECKPOINT"
    )
    # HITL gate before csv_explorer when total profiled rows >= this.
    # Set to 0 to always require approval on the AG-UI path.
    hitl_enabled: bool = Field(default=True, alias="HITL_ENABLED")
    hitl_row_threshold: int = Field(default=25_000, alias="HITL_ROW_THRESHOLD")
    # Critic may send the explorer back; default 0 = fail instead of retry loops.
    critic_max_revisions: int = Field(default=0, alias="CRITIC_MAX_REVISIONS")
    # Explorer sandbox self-repair attempts (traceback + previous code).
    explorer_max_retries: int = Field(default=1, alias="EXPLORER_MAX_RETRIES")
    # Auto-apply quality fixes when risk=safe and confidence >= this.
    quality_auto_apply_confidence: float = Field(
        default=0.8, alias="QUALITY_AUTO_APPLY_CONFIDENCE"
    )
    # Legacy detect→diagnose→act path (off by default; LLM file profile is the gate).
    quality_use_llm: bool = Field(default=False, alias="QUALITY_USE_LLM")
    run_legacy_quality_pipeline: bool = Field(
        default=False, alias="RUN_LEGACY_QUALITY_PIPELINE"
    )
    # Full-file markdown → LLM usability verdict (ready / partial / blocked).
    file_profile_use_llm: bool = Field(default=True, alias="FILE_PROFILE_USE_LLM")
    file_profile_rows_per_chunk: int = Field(
        default=250, alias="FILE_PROFILE_ROWS_PER_CHUNK"
    )
    # Cap STEP 0 sample-LLM prompts (chars). Over budget → drop rows only, then skip.
    file_profile_max_prompt_chars: int = Field(
        default=50_000, alias="FILE_PROFILE_MAX_PROMPT_CHARS"
    )

    # LangSmith observability (SDK also reads these from the process env).
    # Prefer a Tracing Only key (lsv2_tr_…) for the app.
    langsmith_tracing: bool = Field(default=False, alias="LANGSMITH_TRACING")
    langsmith_api_key: str = Field(default="", alias="LANGSMITH_API_KEY")
    langsmith_project: str = Field(
        default="insight-flow-local", alias="LANGSMITH_PROJECT"
    )
    langsmith_workspace_id: str = Field(
        default="", alias="LANGSMITH_WORKSPACE_ID"
    )
    langsmith_endpoint: str = Field(default="", alias="LANGSMITH_ENDPOINT")

    # Durable app logs (rotating file under insight-flow-server/logs by default).
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_dir: str = Field(default="logs", alias="LOG_DIR")
    log_file_max_mb: int = Field(default=10, alias="LOG_FILE_MAX_MB")
    log_file_backup_count: int = Field(default=5, alias="LOG_FILE_BACKUP_COUNT")

    # In-process TTL cache for user-scoped DB read APIs (lists/details).
    api_read_cache_enabled: bool = Field(
        default=True, alias="API_READ_CACHE_ENABLED"
    )
    api_read_cache_ttl_seconds: int = Field(
        default=60, alias="API_READ_CACHE_TTL_SECONDS"
    )
    api_read_cache_max_entries: int = Field(
        default=2048, alias="API_READ_CACHE_MAX_ENTRIES"
    )
    # Auth identity lookup cache (get_current_user). Keep <= access-token lifetime.
    auth_user_cache_ttl_seconds: int = Field(
        default=60, alias="AUTH_USER_CACHE_TTL_SECONDS"
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def _database_url_from_parts(self, *, port: int | None = None) -> str:
        return build_database_url(
            user=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port if port is None else port,
            name=self.db_name,
        )

    @property
    def resolved_database_url(self) -> str:
        """App/runtime URL — prefer pooled (`DB_PORT=6543` or `DATABASE_URL`)."""
        if self.database_url.strip():
            return self.database_url.strip()
        return self._database_url_from_parts()

    @property
    def resolved_database_url_direct(self) -> str:
        """Direct Postgres for Alembic + LangGraph checkpointer (not PgBouncer)."""
        if self.database_url_direct.strip():
            return self.database_url_direct.strip()
        # Pooler on :6543 → same host :5432; otherwise same as runtime URL.
        if self.db_port == 6543 and self.db_host:
            return self._database_url_from_parts(port=5432)
        return self.resolved_database_url

    @property
    def uses_transaction_pooler(self) -> bool:
        return uses_transaction_pooler(self.resolved_database_url)

    @property
    def sync_database_url(self) -> str:
        """Sync URL for Alembic (psycopg v3) — always direct when available."""
        return to_psycopg_url(self.resolved_database_url_direct)

    @property
    def sqlalchemy_database_url(self) -> str:
        """Async SQLAlchemy URL (asyncpg) for the API session pool."""
        return to_asyncpg_url(self.resolved_database_url)


@lru_cache
def get_settings() -> Settings:
    return Settings()
