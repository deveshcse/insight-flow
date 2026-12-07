from uuid import UUID

import pytest
from fastapi import HTTPException

from app.analysis.share_documents import _require_attached_document
from app.analysis.share_service import ResolvedShare


def _resolved(*doc_ids: str) -> ResolvedShare:
    return ResolvedShare(
        conversation_id=UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        owner=object(),  # type: ignore[arg-type]
        allow_ask=True,
        attached_document_ids=[UUID(doc_id) for doc_id in doc_ids],
        share_created_at=None,
    )


def test_require_attached_document_allows_attached() -> None:
    doc_id = UUID("11111111-1111-1111-1111-111111111111")
    _require_attached_document(_resolved(str(doc_id)), document_id=doc_id)


def test_require_attached_document_rejects_foreign() -> None:
    with pytest.raises(HTTPException) as exc:
        _require_attached_document(
            _resolved("11111111-1111-1111-1111-111111111111"),
            document_id=UUID("22222222-2222-2222-2222-222222222222"),
        )
    assert exc.value.status_code == 404
