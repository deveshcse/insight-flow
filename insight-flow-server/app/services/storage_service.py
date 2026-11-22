import re
import unicodedata
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.supabase_client import get_supabase_admin

SIGNED_URL_SECONDS = 60

# Supabase Storage rejects non-ASCII and several punctuation chars (`Invalid key`).
# Keep a conservative ASCII set that also works with signed URLs.
_STORAGE_NAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_storage_filename(filename: str) -> str:
    """ASCII-safe object name for Supabase Storage; preserves extension when present."""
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


def upload_bytes(*, storage_path: str, content: bytes, content_type: str) -> str:
    settings = get_settings()
    bucket = settings.supabase_storage_bucket
    client = get_supabase_admin()
    try:
        client.storage.from_(bucket).upload(
            path=storage_path,
            file=content,
            file_options={
                "content-type": content_type,
                "upsert": "false",
            },
        )
    except Exception as exc:  # noqa: BLE001
        detail = getattr(exc, "message", None) or str(exc) or exc.__class__.__name__
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Storage upload failed: {detail}",
        ) from exc
    return bucket


def download_bytes(storage_path: str) -> bytes:
    settings = get_settings()
    client = get_supabase_admin()
    try:
        data = client.storage.from_(settings.supabase_storage_bucket).download(
            storage_path
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Storage download failed: {exc.__class__.__name__}",
        ) from exc

    if isinstance(data, bytes):
        return data
    if isinstance(data, memoryview):
        return data.tobytes()
    if isinstance(data, bytearray):
        return bytes(data)
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="Storage download returned unexpected payload",
    )


def create_signed_url(storage_path: str, *, expires_in: int = SIGNED_URL_SECONDS) -> str:
    settings = get_settings()
    client = get_supabase_admin()
    try:
        result = client.storage.from_(settings.supabase_storage_bucket).create_signed_url(
            storage_path, expires_in
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Storage signed URL failed: {exc.__class__.__name__}",
        ) from exc

    url = result.get("signedURL") or result.get("signedUrl") or result.get("signed_url")
    if not url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Storage signed URL missing from response",
        )
    return url


def delete_object(storage_path: str) -> None:
    settings = get_settings()
    client = get_supabase_admin()
    try:
        client.storage.from_(settings.supabase_storage_bucket).remove([storage_path])
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Storage delete failed: {exc.__class__.__name__}",
        ) from exc
