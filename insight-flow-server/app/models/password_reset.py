"""Compatibility shim — prefer ``app.auth.token_models``."""

from app.auth.token_models import PasswordResetToken

__all__ = ["PasswordResetToken"]
