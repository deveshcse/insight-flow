"""CORS allowlist by APP_ENV — exact origins, no trailing slash."""

LOCAL_CORS_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
)

DEPLOYED_CORS_ORIGINS = (
    "https://insight-flow-seven-theta.vercel.app",
    "https://www.insightflow.deveshcse.com",
    "https://insightflow.deveshcse.com",
)


def resolve_cors_origins(app_env: str) -> list[str]:
    """Production: deployed frontends only. Other envs also allow localhost."""
    if app_env.strip().lower() == "production":
        return list(DEPLOYED_CORS_ORIGINS)
    return [*LOCAL_CORS_ORIGINS, *DEPLOYED_CORS_ORIGINS]
