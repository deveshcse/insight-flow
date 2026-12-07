from uuid import UUID

from ag_ui.core.types import RunAgentInput

from app.analysis.share_agui import _clamp_document_ids, _with_share_props
from app.analysis.share_service import share_path_for_token


def test_share_path_for_token() -> None:
    assert share_path_for_token("abc123") == "/share/c/abc123"


def test_clamp_keeps_only_allowed_ids() -> None:
    allowed = [
        UUID("11111111-1111-1111-1111-111111111111"),
        UUID("22222222-2222-2222-2222-222222222222"),
    ]
    requested = [
        UUID("22222222-2222-2222-2222-222222222222"),
        UUID("33333333-3333-3333-3333-333333333333"),
    ]
    assert _clamp_document_ids(requested, allowed) == [allowed[1]]


def test_clamp_falls_back_to_all_allowed_when_none_match() -> None:
    allowed = [
        UUID("11111111-1111-1111-1111-111111111111"),
        UUID("22222222-2222-2222-2222-222222222222"),
    ]
    requested = [UUID("33333333-3333-3333-3333-333333333333")]
    assert _clamp_document_ids(requested, allowed) == allowed


def test_clamp_empty_request_uses_allowed() -> None:
    allowed = [UUID("11111111-1111-1111-1111-111111111111")]
    assert _clamp_document_ids([], allowed) == allowed


def test_with_share_props_forces_conversation_and_docs() -> None:
    conversation_id = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
    document_ids = [
        UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"),
        UUID("cccccccc-cccc-cccc-cccc-cccccccccccc"),
    ]
    input_data = RunAgentInput(
        thread_id="t1",
        run_id="r1",
        messages=[],
        tools=[],
        context=[],
        forwarded_props={
            "conversation_id": "other",
            "document_ids": ["dddddddd-dddd-dddd-dddd-dddddddddddd"],
        },
    )
    patched = _with_share_props(
        input_data,
        conversation_id=conversation_id,
        document_ids=document_ids,
    )
    props = patched.forwarded_props or {}
    assert props["conversation_id"] == str(conversation_id)
    assert props["document_ids"] == [str(document_ids[0]), str(document_ids[1])]
    assert props["document_id"] == str(document_ids[0])
