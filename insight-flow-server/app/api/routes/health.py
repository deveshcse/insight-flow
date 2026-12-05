"""Compatibility shim — prefer ``app.health.router``."""

from app.health.router import router

__all__ = ["router"]
