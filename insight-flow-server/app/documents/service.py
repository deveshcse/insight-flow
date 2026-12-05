from datetime import UTC, datetime
import logging
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_read_cache import (
    NS_DOCUMENTS,
    get_model,
    get_model_list,
    invalidate_documents,
    set_model,
    set_model_list,
)
from app.core.config import get_settings
from app.documents.models import Document
from app.auth.models import User
from app.documents import repository as document_repo
from app.connectors.empty_fill import normalize_empty_fill_strategy
from app.documents.schemas import (
    DocumentColumnDraft,
    DocumentColumnPublic,
    DocumentColumnSaveItem,
    DocumentDownloadResponse,
    DocumentProfile,
    DocumentPublic,
    PrepareColumnsResponse,
    SaveColumnsRequest,
)
from app.documents import storage as storage_service
from app.documents.column_profiler import profile_csv_for_columns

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
            "empty_fill_strategy": normalize_empty_fill_strategy(
                getattr(col, "empty_fill_strategy", None)
            ),
            "empty_fill_value": getattr(col, "empty_fill_value", None),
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
    session: AsyncSession,
    *,
    user: User,
    file: UploadFile,
    schedule_pdf_index: bool = True,
) -> DocumentPublic:
    from app.documents.pdf_rag.document_hooks import (
        pdf_upload_profile_fields,
        schedule_pdf_index as enqueue_pdf_index,
    )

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

    profile, profiled_at = pdf_upload_profile_fields(file_type)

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
            profile=profile,
            profiled_at=profiled_at,
        )
        await session.commit()
    except Exception:
        storage_service.delete_object(storage_path)
        raise

    if file_type == "pdf" and schedule_pdf_index:
        enqueue_pdf_index(document_id=document_id, user_id=user.id)

    # Re-load with selectinload so _to_public never hits async lazy-load.
    doc = await document_repo.get_for_user(
        session, document_id=document_id, user_id=user.id
    )
    assert doc is not None
    invalidate_documents(user.id, document_id=document_id)
    public = _to_public(doc)
    set_model(NS_DOCUMENTS, user.id, document_id, public)
    return public


async def reindex_pdf(
    session: AsyncSession, *, user: User, document_id: UUID
) -> DocumentPublic:
    from app.documents.pdf_rag.document_hooks import reindex_pdf_document

    return await reindex_pdf_document(
        session, user=user, document_id=document_id, to_public=_to_public
    )


async def list_documents(session: AsyncSession, *, user: User) -> list[DocumentPublic]:
    cached = get_model_list(NS_DOCUMENTS, user.id, DocumentPublic)
    if cached is not None:
        return cached
    docs = await document_repo.list_for_user(session, user.id)
    public = [_to_public(doc) for doc in docs]
    set_model_list(NS_DOCUMENTS, user.id, public)
    return public


async def get_document(
    session: AsyncSession, *, user: User, document_id: UUID
) -> DocumentPublic:
    cached = get_model(NS_DOCUMENTS, user.id, document_id, DocumentPublic)
    if cached is not None:
        return cached
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    public = _to_public(doc)
    set_model(NS_DOCUMENTS, user.id, document_id, public)
    return public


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
    prior_profile = doc.profile if isinstance(doc.profile, dict) else {}
    prior_context = str(prior_profile.get("user_context") or "").strip() or None
    prior_fills = {
        str(col.original_name): {
            "empty_fill_strategy": normalize_empty_fill_strategy(
                getattr(col, "empty_fill_strategy", None)
            ),
            "empty_fill_value": getattr(col, "empty_fill_value", None),
        }
        for col in _loaded_columns(doc)
    }
    try:
        from app.connectors.llm_file_profile import cacheable_file_profile
        from app.connectors.structure_profile import profile_file_structure

        # STEP 0: detectors + small LLM sample → rules → ranges (cached).
        file_verdict = profile_file_structure(
            content,
            filename=doc.filename,
            user_context=prior_context,
        )
        columns, profile = profile_csv_for_columns(
            content,
            filename=doc.filename,
            user_context=prior_context,
        )
        if prior_context:
            profile["user_context"] = prior_context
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
            empty_fill_strategy=prior_fills.get(str(c["original_name"]), {}).get(
                "empty_fill_strategy", "leave"
            ),
            empty_fill_value=prior_fills.get(str(c["original_name"]), {}).get(
                "empty_fill_value"
            ),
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
        # Persist analyst notes (empty string clears).
        if payload.profile.user_context is not None:
            text = str(payload.profile.user_context).strip()
            profile_dict["user_context"] = text or None
        elif isinstance(doc.profile, dict) and doc.profile.get("user_context"):
            profile_dict["user_context"] = doc.profile.get("user_context")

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
    invalidate_documents(user.id, document_id=document_id)
    public = _to_public(doc)
    set_model(NS_DOCUMENTS, user.id, document_id, public)
    return public


async def list_columns(
    session: AsyncSession, *, user: User, document_id: UUID
) -> list[DocumentColumnPublic]:
    cached = get_model(NS_DOCUMENTS, user.id, document_id, DocumentPublic)
    if cached is not None:
        return list(cached.columns)
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    public = _to_public(doc)
    set_model(NS_DOCUMENTS, user.id, document_id, public)
    return list(public.columns)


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


async def delete_document(
    session: AsyncSession, *, user: User, document_id: UUID
) -> None:
    doc = await _owned_document(session, user_id=user.id, document_id=document_id)
    storage_path = doc.storage_path
    await document_repo.delete_document(session, doc)
    await session.commit()
    invalidate_documents(user.id, document_id=document_id)
    storage_service.delete_object(storage_path)


def _save_item_to_dict(item: DocumentColumnSaveItem) -> dict[str, Any]:
    display = item.display_name.strip() or item.original_name
    strategy = normalize_empty_fill_strategy(item.empty_fill_strategy)
    fill_value = item.empty_fill_value
    if strategy != "constant":
        fill_value = None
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
        "empty_fill_strategy": "leave" if item.is_ignored else strategy,
        "empty_fill_value": None if item.is_ignored else fill_value,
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
