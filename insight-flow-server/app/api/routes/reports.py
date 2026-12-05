"""Compatibility shim — prefer ``app.reports.router``."""

from app.reports.router import router

__all__ = ["router"]
