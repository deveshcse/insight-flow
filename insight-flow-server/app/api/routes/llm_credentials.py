"""Compatibility shim — prefer ``app.settings.router``."""

from app.settings.router import router

__all__ = ["router"]
