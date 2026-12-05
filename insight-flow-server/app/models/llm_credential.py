"""Compatibility shim — prefer ``app.settings.models``."""

from app.settings.models import UserLlmCredential

__all__ = ["UserLlmCredential"]
