"""Compatibility shim — prefer ``app.auth.models``."""

from app.auth.models import User

__all__ = ["User"]
