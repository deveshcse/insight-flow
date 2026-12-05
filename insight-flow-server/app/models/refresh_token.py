"""Compatibility shim — prefer ``app.auth.token_models``."""

from app.auth.token_models import RefreshToken

__all__ = ["RefreshToken"]
