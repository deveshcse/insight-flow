from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.db_url import (
    build_database_url,
    to_asyncpg_url,
    to_direct_database_url,
    to_psycopg_url,
    uses_transaction_pooler,
)

# insight-flow-server/ — loads only this app's `.env`
SERVER_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=SERVER_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(alias="APP_NAME")
    app_env: str = Field(alias="APP_ENV")
    debug: bool = Field(alias="DEBUG")

    api_host: str = Field(alias="API_HOST")
    api_port: int = Field(alias="API_PORT")
    cors_origins: str = Field(alias="CORS_ORIGINS")

    jwt_secret: str = Field(alias="JWT_SECRET")
    jwt_algorithm: str = Field(alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    jwt_refresh_token_expire_days: int = Field(
        alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS"
    )

    smtp_host: str = Field(alias="SMTP_HOST")
    smtp_port: int = Field(alias="SMTP_PORT")
    smtp_user: str = Field(alias="SMTP_USER")
    smtp_pass: str = Field(alias="SMTP_PASS")
    from_email: str = Field(alias="FROM_EMAIL")
    password_reset_url_base: str = Field(alias="PASSWORD_RESET_URL_BASE")

    # Split DB vars allow raw special characters in the password (e.g. @).
    db_user: str = Field(default="", alias="DB_USER")
    db_password: str = Field(default="", alias="DB_PASSWORD")
    db_host: str = Field(default="", alias="DB_HOST")
    db_port: int = Field(default=5432, alias="DB_PORT")
    db_name: str = Field(default="", alias="DB_NAME")
    # Neon: DATABASE_URL = direct; DATABASE_URL_POOLED = PgBouncer for the API.
    database_url: str = Field(default="", alias="DATABASE_URL")
    database_url_pooled: str = Field(default="", alias="DATABASE_URL_POOLED")

    # Neon Object Storage (S3-compatible). S3_* keys avoid Vercel AWS_* stripping.
    s3_access_key_id: str = Field(alias="S3_ACCESS_KEY_ID")
    s3_secret_access_key: str = Field(alias="S3_SECRET_ACCESS_KEY")
    aws_endpoint_url_s3: str = Field(alias="AWS_ENDPOINT_URL_S3")
    aws_region: str = Field(alias="AWS_REGION")
    storage_bucket: str = Field(alias="S3_BUCKET")
    max_upload_size_mb: int = Field(alias="MAX_UPLOAD_SIZE_MB")

    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    mistral_api_key: str = Field(default="", alias="MISTRAL_API_KEY")
    credentials_encryption_key: str = Field(alias="CREDENTIALS_ENCRYPTION_KEY")
    # Product defaults — override via env only when needed.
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
    pdf_rag_max_tool_rounds: int = Field(default=4, alias="PDF_RAG_MAX_TOOL_ROUNDS")
    pdf_ocr_enabled: bool = Field(default=True, alias="PDF_OCR_ENABLED")
    pdf_ocr_model: str = Field(
        default="gemini-3.1-flash-lite", alias="PDF_OCR_MODEL"
    )
    pdf_ocr_max_pages: int = Field(default=40, alias="PDF_OCR_MAX_PAGES")

    question_similarity_threshold: float = Field(
        default=0.975, alias="QUESTION_SIMILARITY_THRESHOLD"
    )

    langgraph_checkpoint: str = Field(
        default="postgres", alias="LANGGRAPH_CHECKPOINT"
    )
    hitl_enabled: bool = Field(default=True, alias="HITL_ENABLED")
    hitl_row_threshold: int = Field(default=25000, alias="HITL_ROW_THRESHOLD")
    critic_max_revisions: int = Field(default=0, alias="CRITIC_MAX_REVISIONS")
    explorer_max_retries: int = Field(default=1, alias="EXPLORER_MAX_RETRIES")
    quality_auto_apply_confidence: float = Field(
        default=0.8, alias="QUALITY_AUTO_APPLY_CONFIDENCE"
    )
    quality_use_llm: bool = Field(default=False, alias="QUALITY_USE_LLM")
    run_legacy_quality_pipeline: bool = Field(
        default=False, alias="RUN_LEGACY_QUALITY_PIPELINE"
    )
    file_profile_use_llm: bool = Field(default=True, alias="FILE_PROFILE_USE_LLM")
    file_profile_rows_per_chunk: int = Field(
        default=250, alias="FILE_PROFILE_ROWS_PER_CHUNK"
    )
    file_profile_max_prompt_chars: int = Field(
        default=50000, alias="FILE_PROFILE_MAX_PROMPT_CHARS"
    )

    langsmith_tracing: bool = Field(default=False, alias="LANGSMITH_TRACING")
    langsmith_api_key: str = Field(default="", alias="LANGSMITH_API_KEY")
    langsmith_project: str = Field(
        default="insight-flow-local", alias="LANGSMITH_PROJECT"
    )
    langsmith_workspace_id: str = Field(
        default="", alias="LANGSMITH_WORKSPACE_ID"
    )
    langsmith_endpoint: str = Field(default="", alias="LANGSMITH_ENDPOINT")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_dir: str = Field(default="logs", alias="LOG_DIR")
    log_file_max_mb: int = Field(default=10, alias="LOG_FILE_MAX_MB")
    log_file_backup_count: int = Field(default=5, alias="LOG_FILE_BACKUP_COUNT")

    api_read_cache_enabled: bool = Field(
        default=True, alias="API_READ_CACHE_ENABLED"
    )
    api_read_cache_ttl_seconds: int = Field(
        default=60, alias="API_READ_CACHE_TTL_SECONDS"
    )
    api_read_cache_max_entries: int = Field(
        default=2048, alias="API_READ_CACHE_MAX_ENTRIES"
    )
    auth_user_cache_ttl_seconds: int = Field(
        default=60, alias="AUTH_USER_CACHE_TTL_SECONDS"
    )
    # Bump to force every user to re-accept Terms (stored on users.terms_accepted_version).
    terms_version: str = Field(default="1", alias="TERMS_VERSION")

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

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
        """App/runtime URL — prefer `DATABASE_URL_POOLED`, else `DATABASE_URL`."""
        if self.database_url_pooled.strip():
            return self.database_url_pooled.strip()
        if self.database_url.strip():
            return self.database_url.strip()
        return self._database_url_from_parts()

    @property
    def resolved_database_url_direct(self) -> str:
        """Direct Postgres for Alembic + LangGraph checkpointer (not PgBouncer)."""
        direct = self.database_url.strip()
        if direct and not uses_transaction_pooler(direct):
            return direct
        if direct:
            return to_direct_database_url(direct)
        pooled = self.resolved_database_url
        if uses_transaction_pooler(pooled):
            return to_direct_database_url(pooled)
        return pooled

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
