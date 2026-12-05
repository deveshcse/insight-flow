"""Compatibility shim — prefer ``app.documents.router``."""

from app.documents.router import router

__all__ = ["router"]
