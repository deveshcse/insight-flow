"""File + console logging so failures survive terminal scroll / restarts."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import SERVER_ROOT, Settings, get_settings

_CONFIGURED = False
_LOG_PATH: Path | None = None

DEFAULT_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)


def log_file_path(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    raw = (settings.log_dir or "").strip()
    if raw:
        path = Path(raw)
        if not path.is_absolute():
            path = SERVER_ROOT / path
    else:
        path = SERVER_ROOT / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path / "insight-flow.log"


def configure_logging(settings: Settings | None = None) -> Path:
    """Attach rotating file + stderr handlers to the root logger (once)."""
    global _CONFIGURED, _LOG_PATH
    settings = settings or get_settings()
    path = log_file_path(settings)
    if _CONFIGURED and _LOG_PATH == path:
        return path

    level_name = (settings.log_level or "INFO").strip().upper()
    level = getattr(logging, level_name, logging.INFO)
    formatter = logging.Formatter(DEFAULT_FORMAT)

    root = logging.getLogger()
    root.setLevel(level)

    # Drop prior handlers we own so reload doesn't duplicate lines.
    for handler in list(root.handlers):
        if getattr(handler, "_insight_flow_log", False):
            root.removeHandler(handler)
            handler.close()

    file_handler = RotatingFileHandler(
        path,
        maxBytes=max(1, int(settings.log_file_max_mb)) * 1024 * 1024,
        backupCount=max(1, int(settings.log_file_backup_count)),
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    file_handler._insight_flow_log = True  # type: ignore[attr-defined]
    root.addHandler(file_handler)

    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setFormatter(formatter)
    stderr_handler.setLevel(level)
    stderr_handler._insight_flow_log = True  # type: ignore[attr-defined]
    root.addHandler(stderr_handler)

    # Keep noisy libs quieter unless debugging.
    if level > logging.DEBUG:
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)
        logging.getLogger("httpx2").setLevel(logging.WARNING)
        logging.getLogger("watchfiles").setLevel(logging.WARNING)
        logging.getLogger("watchfiles.main").setLevel(logging.WARNING)
        logging.getLogger("uvicorn.access").setLevel(logging.INFO)

    _CONFIGURED = True
    _LOG_PATH = path
    root.info("File logging enabled → %s", path)
    return path
