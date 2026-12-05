"""Compatibility shim — prefer ``app.documents.models``."""

from app.documents.models import Document, DocumentColumn

__all__ = ["Document", "DocumentColumn"]
