"""Fernet credential crypto round-trips."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.core.config import Settings
from app.core.credential_crypto import (
    decrypt_secret,
    encrypt_secret,
    key_last4,
)


def test_encrypt_decrypt_round_trip() -> None:
    settings = Settings(
        JWT_SECRET="test-jwt-secret-for-crypto",
        CREDENTIALS_ENCRYPTION_KEY="",
    )
    token = encrypt_secret("sk-test-abcdef", settings=settings)
    assert token != "sk-test-abcdef"
    assert decrypt_secret(token, settings=settings) == "sk-test-abcdef"


def test_wrong_key_fails_closed() -> None:
    a = Settings(CREDENTIALS_ENCRYPTION_KEY="alpha-secret-key")
    b = Settings(CREDENTIALS_ENCRYPTION_KEY="beta-secret-key")
    token = encrypt_secret("sk-test", settings=a)
    with pytest.raises(HTTPException) as exc:
        decrypt_secret(token, settings=b)
    assert exc.value.status_code == 500


def test_key_last4() -> None:
    assert key_last4("abcd1234") == "1234"
    assert key_last4("ab") == "**ab"
