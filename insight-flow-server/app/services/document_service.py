from datetime import UTC, datetime
import logging
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.document import Document
from app.models.user import User
from app.repositories import documents as document_repo
from app.schemas.documents import (
    DocumentColumnDraft,
    DocumentColumnPublic,
    DocumentColumnSaveItem,
    DocumentDownloadResponse,
    DocumentProfile,
    DocumentPublic,
    DocumentRowPublic,
    DocumentRowsResponse,
    PrepareColumnsResponse,
    SaveColumnsRequest,
    SaveFileProfileRequest,
)
from app.services import storage_service
from app.services.column_profiler import profile_csv_for_columns

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".pdf"}
CONTENT_TYPES = {
    ".csv": "text/csv",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".pdf": "application/pdf",
}
COLUMN_REVIEW_TYPES = {"csv"}


def _validate_filename(filename: str | None) -> tuple[str, str]:
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Filename is required"
        )
    name = Path(filename).name
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    return name, ext


def _loaded_columns(doc: Document) -> list:
    """Read columns without triggering async lazy-load (MissingGreenlet)."""
    loaded = doc.__dict__.get("columns")
    if loaded is None:
        return []
    return list(loaded)


def _to_public(doc: Document) -> DocumentPublic:
    profile: DocumentProfile | None = None
    if isinstance(doc.profile, dict):
        try:
            profile = DocumentProfile.model_validate(doc.profile)
        except Exception:  # noqa: BLE001
            profile = None
    return DocumentPublic(
        id=doc.id,
        filename=doc.filename,
        file_type=doc.file_type,
        size_bytes=doc.size_bytes,
        profile=profile,
        profiled_at=doc.profiled_at,
        columns_configured_at=doc.columns_configured_at,
        columns=[
            DocumentColumnPublic.model_validate(col) for col in _loaded_columns(doc)
        ],
        created_at=doc.created_at,
    )


def _column_dicts_for_analysis(doc: Document) -> list[dict[str, Any]]:
    return [
        {
            "position": col.position,
            "original_name": col.original_name,
            "display_name": col.display_name,
            "description": col.description,
            "dtype": col.dtype,
            "role": col.role,
            "null_count": col.null_count,
            "unique_count": col.unique_count,
            "sample_values": col.sample_values or [],
            "is_ignored": col.is_ignored,
            "ignore_reason": col.ignore_reason,
        }
        for col in _loaded_columns(doc)
    ]


def build_analysis_profile(doc: Document) -> dict[str, Any]:
    """Document-level profile merged with saved active column metadata for LLMs."""
    base: dict[str, Any] = dict(doc.profile) if isinstance(doc.profile, dict) else {}
    columns = _loaded_columns(doc)
    active = [c for c in columns if not c.is_ignored]
    base["columns"] = [
        {
            "name": c.display_name,
            "original_name": c.original_name,
            "dtype": c.dtype or "unknown",
            "role": c.role,
            "missing": c.null_count,
            "unique": c.unique_count,
            "description": c.description,
            "values": list(c.sample_values or [])[:25],
        }
        for c in active
    ]
    base["column_count"] = len(active)
    base["ignored_columns"] = [
        {
            "name": c.original_name,
            "display_name": c.display_name,
            "reason": c.ignore_reason,
        }
        for c in columns
        if c.is_ignored
    ]
    return base


async def upload_document(
    session: AsyncSession, *, user: User, file: UploadFile
) -> DocumentPublic:
    settings = get_settings()
    filename, ext = _validate_filename(file.filename)
    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file"
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_size_mb} MB limit",
        )

    file_type = ext.lstrip(".")
    document_id = uuid4()
    storage_path = storage_service.build_storage_path(user.id, document_id, filename)
    content_type = file.content_type or CONTENT_TYPES[ext]
    bucket = storage_service.upload_bytes(
        storage_path=storage_path,
        content=content,
        content_type=content_type,
    )

    try:
        await document_repo.create_document(
            session,
            document_id=document_id,
            user_id=user.id,
            filename=filename,
            storage_bucket=bucket,
            storage_path=storage_path,
            file_type=file_type,
            size_bytes=len(content),
            profile=None,
            profiled_at=None,
        )
        await session.commit()
    except Exception:
        storage_service.delete_object(storage_path)
        raise

    # Re-load with selectinload so _to_public never hits async lazy-load.
    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user.id
    )
    assert doc is not None
    return _to_public(doc)


async def list_documents(session: AsyncSession, *, user: User) -> list[DocumentPublic]:
    docs = await document_repo.list_for_user(session, user.id)
    return [_to_public(doc) for doc in docs]


async def get_document(
    session: AsyncSession, *, user: User, document_id: UUID
) -> DocumentPublic:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    return _to_public(doc)


async def prepare_columns(
    session: AsyncSession, *, user: User, document_id: UUID
) -> PrepareColumnsResponse:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    if (doc.file_type or "").lower() not in COLUMN_REVIEW_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Column review is currently only supported for CSV files",
        )

    content = storage_service.download_bytes(doc.storage_path)
    try:
        from app.connectors.llm_file_profile import cacheable_file_profile
        from app.connectors.structure_profile import profile_file_structure

        # STEP 0: detectors + small LLM sample → rules → ranges (cached).
        file_verdict = profile_file_structure(content, filename=doc.filename)
        columns, profile = profile_csv_for_columns(content, filename=doc.filename)
        profile["file_profile"] = cacheable_file_profile(file_verdict)
        if file_verdict.get("rules") is not None:
            profile["file_profile"]["rules"] = file_verdict.get("rules")
        if file_verdict.get("signal_kinds") is not None:
            profile["file_profile"]["signal_kinds"] = file_verdict.get(
                "signal_kinds"
            )
        handling = str(file_verdict.get("data_handling") or "").strip()
        if handling:
            notes = list(profile.get("notes") or [])
            if handling not in notes:
                notes.append(handling)
            profile["notes"] = notes
        for finding in file_verdict.get("findings") or []:
            text = str(finding).strip()
            if not text:
                continue
            warnings = list(profile.get("warnings") or [])
            if text not in warnings:
                warnings.append(text)
            profile["warnings"] = warnings
        if file_verdict.get("needs_user_confirm"):
            warnings = list(profile.get("warnings") or [])
            tip = "File structure is ambiguous — confirm before heavy analysis."
            if tip not in warnings:
                warnings.append(tip)
            profile["warnings"] = warnings
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        detail = str(exc) or exc.__class__.__name__
        logger.exception(
            "prepare_columns failed document_id=%s filename=%s: %s",
            document_id,
            doc.filename,
            detail,
        )
        # App-level failure (LLM / parse / validate) — not an upstream gateway.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not prepare columns: {detail}",
        ) from exc

    drafts = [
        DocumentColumnDraft(
            position=int(c["position"]),
            original_name=str(c["original_name"]),
            display_name=str(c.get("display_name") or c["original_name"]),
            description=c.get("description"),
            dtype=c.get("dtype"),
            role=c.get("role"),
            null_count=int(c.get("null_count") or 0),
            unique_count=int(c.get("unique_count") or 0),
            sample_values=list(c.get("sample_values") or []),
            is_ignored=bool(c.get("is_ignored")),
            ignore_reason=c.get("ignore_reason"),
        )
        for c in columns
    ]
    return PrepareColumnsResponse(
        document_id=doc.id,
        filename=doc.filename,
        profile=DocumentProfile.model_validate(profile),
        columns=drafts,
    )


async def save_columns(
    session: AsyncSession,
    *,
    user: User,
    document_id: UUID,
    payload: SaveColumnsRequest,
) -> DocumentPublic:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    if (doc.file_type or "").lower() not in COLUMN_REVIEW_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Column review is currently only supported for CSV files",
        )
    if not payload.columns:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one column is required",
        )

    now = datetime.now(UTC)
    column_rows = [_save_item_to_dict(item) for item in payload.columns]
    profile_dict: dict[str, Any] | None = None
    if payload.profile is not None:
        profile_dict = payload.profile.model_dump()
        # Align profile column list with saved active metadata for suggestions.
        profile_dict["columns"] = [
            {
                "name": row["display_name"],
                "dtype": row.get("dtype") or "unknown",
                "null_count": row["null_count"],
                "null_pct": 0.0,
                "unique_count": row["unique_count"],
                "sample_values": row.get("sample_values") or [],
            }
            for row in column_rows
            if not row["is_ignored"]
        ]
        profile_dict["column_count"] = sum(
            1 for row in column_rows if not row["is_ignored"]
        )
        # Keep cached STEP 0 verdict across column edits / re-saves.
        if payload.profile.file_profile:
            profile_dict["file_profile"] = dict(payload.profile.file_profile)
        elif isinstance(doc.profile, dict) and isinstance(
            doc.profile.get("file_profile"), dict
        ):
            profile_dict["file_profile"] = dict(doc.profile["file_profile"])

    doc = await document_repo.replace_columns(
        session,
        doc,
        columns=column_rows,
        profile=profile_dict,
        configured_at=now,
    )
    await session.commit()
    doc = await document_repo.get_for_user(
        session, document_id=doc.id, user_id=user.id
    )
    assert doc is not None
    return _to_public(doc)


async def list_columns(
    session: AsyncSession, *, user: User, document_id: UUID
) -> list[DocumentColumnPublic]:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    return [
        DocumentColumnPublic.model_validate(col) for col in _loaded_columns(doc)
    ]


async def get_download(
    session: AsyncSession, *, user: User, document_id: UUID
) -> DocumentDownloadResponse:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    url = storage_service.create_signed_url(doc.storage_path)
    return DocumentDownloadResponse(
        document_id=doc.id,
        filename=doc.filename,
        download_url=url,
        expires_in_seconds=storage_service.SIGNED_URL_SECONDS,
    )


async def list_document_rows(
    session: AsyncSession,
    *,
    user: User,
    document_id: UUID,
    offset: int = 0,
    limit: int = 100,
    status_filter: str = "all",
) -> DocumentRowsResponse:
    """Paginated raw rows with keep/ignore status from cached file_profile."""
    from app.connectors.llm_file_profile import (
        cached_file_profile_from_document_profile,
        load_csv_as_text_table,
    )
    from app.connectors.structure_profile import row_in_ranges

    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    if (doc.file_type or "").lower() not in COLUMN_REVIEW_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Row review is currently only supported for CSV files",
        )

    filter_key = str(status_filter or "all").strip().lower()
    if filter_key not in {"all", "keep", "ignore"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="status must be one of: all, keep, ignore",
        )

    content = storage_service.download_bytes(doc.storage_path)
    header, data = load_csv_as_text_table(content)
    total = len(data)
    profile = doc.profile if isinstance(doc.profile, dict) else {}
    fp = cached_file_profile_from_document_profile(profile) or {}
    ignored = list(fp.get("ignored_row_ranges") or [])
    usable = list(fp.get("usable_row_ranges") or [])
    if not usable and not ignored and total:
        # No structure profile yet — treat all as keep.
        usable = [{"start": 0, "end": total}]

    def _is_ignore(idx: int) -> bool:
        return bool(
            row_in_ranges(idx, ignored)
            or (usable and not row_in_ranges(idx, usable))
        )

    # Build keep/ignore membership once so counts and ?status= pagination agree
    # (summing usable/ignored ranges alone can hide gaps when ignored is empty).
    ignore_flags = [_is_ignore(idx) for idx in range(total)] if total else []
    ignored_n = sum(1 for flag in ignore_flags if flag)
    kept = max(0, total - ignored_n)

    start = max(0, int(offset))
    page_size = max(1, min(int(limit), 500))

    if filter_key == "all":
        end = min(total, start + page_size)
        page_indices = list(range(start, end))
        page_total = total
    else:
        want_ignore = filter_key == "ignore"
        matching = [
            idx for idx, flag in enumerate(ignore_flags) if flag is want_ignore
        ]
        page_total = len(matching)
        page_indices = matching[start : start + page_size]

    rows: list[DocumentRowPublic] = []
    for idx in page_indices:
        is_ignore = bool(ignore_flags[idx]) if idx < len(ignore_flags) else _is_ignore(idx)
        values = {
            header[c_i] if c_i < len(header) else f"col_{c_i}": (
                data[idx][c_i] if c_i < len(data[idx]) else ""
            )
            for c_i in range(len(header))
        }
        rows.append(
            DocumentRowPublic(
                row_index=idx,
                status="ignore" if is_ignore else "keep",
                values=values,
            )
        )

    return DocumentRowsResponse(
        document_id=doc.id,
        filename=doc.filename,
        columns=header,
        total_rows=page_total,
        offset=start,
        limit=page_size,
        kept=kept,
        ignored=ignored_n,
        status_filter=filter_key,  # type: ignore[arg-type]
        file_row_count=total,
        analysis_status=fp.get("analysis_status"),
        data_handling=fp.get("data_handling"),
        rows=rows,
    )


async def save_file_profile(
    session: AsyncSession,
    *,
    user: User,
    document_id: UUID,
    payload: SaveFileProfileRequest,
) -> DocumentPublic:
    """Update cached STEP 0 ranges after user edits in the data table."""
    from app.connectors.llm_file_profile import (
        cacheable_file_profile,
        merge_ranges,
    )

    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    now = datetime.now(UTC)
    base = dict(doc.profile) if isinstance(doc.profile, dict) else {}
    prev = dict(base.get("file_profile") or {}) if isinstance(base.get("file_profile"), dict) else {}

    usable = merge_ranges(list(payload.usable_row_ranges or []))
    ignored = merge_ranges(list(payload.ignored_row_ranges or []))
    status = payload.analysis_status
    if status is None:
        if not usable:
            status = "blocked"
        elif ignored:
            status = "partial"
        else:
            status = "ready"

    next_fp = cacheable_file_profile(
        {
            **prev,
            "analysis_status": status,
            "usable_row_ranges": usable,
            "ignored_row_ranges": ignored,
            "data_handling": (
                payload.data_handling
                or prev.get("data_handling")
                or f"Data handling: user-reviewed ranges; status={status}."
            ),
            "needs_user_confirm": (
                bool(payload.needs_user_confirm)
                if payload.needs_user_confirm is not None
                else False
            ),
            "assumptions": list(prev.get("assumptions") or [])
            + ["user edited keep/ignore ranges in data table"],
            "rows_before": prev.get("rows_before"),
            "rows_after": sum(r["end"] - r["start"] for r in usable),
        }
    )
    base["file_profile"] = next_fp
    doc = await document_repo.update_profile(
        session, doc, profile=base, profiled_at=now
    )
    await session.commit()
    doc = await document_repo.get_for_user(
        session, document_id=doc.id, user_id=user.id
    )
    assert doc is not None
    return _to_public(doc)


async def delete_document(
    session: AsyncSession, *, user: User, document_id: UUID
) -> None:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    storage_path = doc.storage_path
    await document_repo.delete_document(session, doc)
    await session.commit()
    storage_service.delete_object(storage_path)


def _save_item_to_dict(item: DocumentColumnSaveItem) -> dict[str, Any]:
    display = item.display_name.strip() or item.original_name
    return {
        "position": item.position,
        "original_name": item.original_name,
        "display_name": display,
        "description": item.description,
        "dtype": item.dtype,
        "role": item.role,
        "null_count": item.null_count,
        "unique_count": item.unique_count,
        "sample_values": item.sample_values,
        "is_ignored": item.is_ignored,
        "ignore_reason": item.ignore_reason
        if item.is_ignored
        else None,
    }


async def _owned_document(
    session: AsyncSession, *, user_id: UUID, document_id: UUID
) -> Document:
    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user_id
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return doc
