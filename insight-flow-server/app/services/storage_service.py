import re
import unicodedata
from pathlib import Path
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.object_storage_client import get_object_storage_client

SIGNED_URL_SECONDS = 60

# Neon Object Storage (S3) keys should stay ASCII-safe for predictable URLs.
_STORAGE_NAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_storage_filename(filename: str) -> str:
    """ASCII-safe object name; preserves extension when present."""
    name = Path(filename.replace("\\", "/")).name.strip() or "file"
    stem = Path(name).stem
    suffix = Path(name).suffix.lower()

    stem = unicodedata.normalize("NFKD", stem)
    stem = stem.encode("ascii", "ignore").decode("ascii")
    stem = _STORAGE_NAME_SAFE.sub("_", stem)
    stem = re.sub(r"_+", "_", stem).strip("._-") or "file"
    return f"{stem}{suffix}"


def build_storage_path(user_id: UUID, document_id: UUID, filename: str) -> str:
    safe_name = sanitize_storage_filename(filename)
    return f"{user_id}/{document_id}/{safe_name}"


def _storage_error(action: str, exc: Exception) -> HTTPException:
    detail = getattr(exc, "message", None) or str(exc) or exc.__class__.__name__
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Storage {action} failed: {detail}",
    )


def upload_bytes(*, storage_path: str, content: bytes, content_type: str) -> str:
    settings = get_settings()
    bucket = settings.storage_bucket
    client = get_object_storage_client()
    try:
        client.put_object(
            Bucket=bucket,
            Key=storage_path,
            Body=content,
            ContentType=content_type,
        )
    except (ClientError, BotoCoreError) as exc:
        raise _storage_error("upload", exc) from exc
    return bucket


def download_bytes(storage_path: str) -> bytes:
    settings = get_settings()
    client = get_object_storage_client()
    try:
        response = client.get_object(
            Bucket=settings.storage_bucket,
            Key=storage_path,
        )
        body = response["Body"].read()
    except (ClientError, BotoCoreError) as exc:
        raise _storage_error("download", exc) from exc

    if isinstance(body, bytes):
        return body
    if isinstance(body, memoryview):
        return body.tobytes()
    if isinstance(body, bytearray):
        return bytes(body)
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="Storage download returned unexpected payload",
    )


def create_signed_url(storage_path: str, *, expires_in: int = SIGNED_URL_SECONDS) -> str:
    settings = get_settings()
    client = get_object_storage_client()
    try:
        url = client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": settings.storage_bucket,
                "Key": storage_path,
            },
            ExpiresIn=expires_in,
        )
    except (ClientError, BotoCoreError) as exc:
        raise _storage_error("signed URL", exc) from exc

    if not url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Storage signed URL missing from response",
        )
    return url


def delete_object(storage_path: str) -> None:
    settings = get_settings()
    client = get_object_storage_client()
    try:
        client.delete_object(
            Bucket=settings.storage_bucket,
            Key=storage_path,
        )
    except (ClientError, BotoCoreError) as exc:
        raise _storage_error("delete", exc) from exc
