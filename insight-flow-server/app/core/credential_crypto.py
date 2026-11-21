"""Fernet encrypt/decrypt for user LLM credentials (never log plaintext)."""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, status

from app.core.config import Settings, get_settings


def _fernet_key_bytes(settings: Settings) -> bytes:
    raw = (settings.credentials_encryption_key or "").strip()
    if not raw:
        jwt = (settings.jwt_secret or "").strip()
        if not jwt:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "CREDENTIALS_ENCRYPTION_KEY (or JWT_SECRET) is not configured"
                ),
            )
        # Local-dev fallback: derive a stable Fernet key from JWT_SECRET.
        digest = hashlib.sha256(f"insightflow-creds:{jwt}".encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)
    # Accept raw Fernet key or any secret string (hash to 32 bytes).
    try:
        if len(raw) == 44:
            Fernet(raw.encode("utf-8"))
            return raw.encode("utf-8")
    except (ValueError, InvalidToken, Exception):
        pass
    digest = hashlib.sha256(raw.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def _fernet(settings: Settings | None = None) -> Fernet:
    settings = settings or get_settings()
    return Fernet(_fernet_key_bytes(settings))


def encrypt_secret(plaintext: str, *, settings: Settings | None = None) -> str:
    value = (plaintext or "").strip()
    if not value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="API key must not be empty",
        )
    return _fernet(settings).encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str, *, settings: Settings | None = None) -> str:
    try:
        return _fernet(settings).decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stored credential could not be decrypted",
        ) from exc


def key_last4(api_key: str) -> str:
    cleaned = (api_key or "").strip()
    if len(cleaned) < 4:
        return cleaned.rjust(4, "*")[-4:]
    return cleaned[-4:]
