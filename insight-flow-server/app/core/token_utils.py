import hashlib
import secrets


def generate_opaque_token(nbytes: int = 32) -> str:
    """Create a URL-safe opaque token for refresh/reset flows."""
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    """Store only a SHA-256 digest of opaque tokens."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
