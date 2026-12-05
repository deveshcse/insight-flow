"""Compatibility shim — prefer ``app.documents.chunk_models``."""

from app.documents.chunk_models import DocumentChunk

__all__ = ["DocumentChunk"]
