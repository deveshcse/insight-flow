import uvicorn

from app.core.config import get_settings
from app.core.logging_setup import configure_logging


def main() -> None:
    settings = get_settings()
    configure_logging(settings)
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.app_env == "development",
        # Keep our root handlers (rotating file + stderr); don't replace them.
        log_config=None,
    )


if __name__ == "__main__":
    main()
