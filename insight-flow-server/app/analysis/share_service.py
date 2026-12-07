from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.analysis import repository as conversation_repo
from app.analysis.conversation_docs import conversation_documents_public
from app.analysis.schemas import ConversationMessagePublic
from app.analysis.share_repository import (
    create_share,
    get_active_for_conversation,
    get_by_token_hash,
    is_share_row_active,
    load_conversation_detail,
    revoke_active_for_conversation,
)
from app.analysis.share_schemas import (
    ConversationShareCreateResponse,
    ConversationShareStatus,
    SharedConversationDetail,
)
from app.auth import repository as user_repo
from app.auth.models import User
from app.core.token_utils import generate_opaque_token, hash_token


def share_path_for_token(token: str) -> str:
    return f"/share/c/{token}"


async def create_share_link(
    session: AsyncSession,
    *,
    user: User,
    conversation_id: UUID,
    allow_ask: bool = True,
) -> ConversationShareCreateResponse:
    """Mint a new opaque link. Prior active links for this chat stay valid."""
    conversation = await conversation_repo.get_for_user(
        session, conversation_id=conversation_id, user_id=user.id
    )
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    raw = generate_opaque_token()
    row = await create_share(
        session,
        conversation_id=conversation_id,
        created_by=user.id,
        token_hash=hash_token(raw),
        allow_ask=allow_ask,
    )
    await session.commit()
    return ConversationShareCreateResponse(
        conversation_id=conversation_id,
        token=raw,
        path=share_path_for_token(raw),
        allow_ask=row.allow_ask,
        created_at=row.created_at,
    )


# Back-compat alias for imports that still use the old name.
create_or_rotate_share = create_share_link


async def share_status(
    session: AsyncSession, *, user: User, conversation_id: UUID
) -> ConversationShareStatus:
    conversation = await conversation_repo.get_for_user(
        session, conversation_id=conversation_id, user_id=user.id
    )
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    row = await get_active_for_conversation(
        session, conversation_id=conversation_id
    )
    if not row:
        return ConversationShareStatus(
            conversation_id=conversation_id, active=False
        )
    return ConversationShareStatus(
        conversation_id=conversation_id,
        active=True,
        allow_ask=row.allow_ask,
        created_at=row.created_at,
    )


async def revoke_share(
    session: AsyncSession, *, user: User, conversation_id: UUID
) -> None:
    conversation = await conversation_repo.get_for_user(
        session, conversation_id=conversation_id, user_id=user.id
    )
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    await revoke_active_for_conversation(
        session, conversation_id=conversation_id
    )
    await session.commit()


class ResolvedShare:
    def __init__(
        self,
        *,
        conversation_id: UUID,
        owner: User,
        allow_ask: bool,
        attached_document_ids: list[UUID],
        share_created_at,
    ) -> None:
        self.conversation_id = conversation_id
        self.owner = owner
        self.allow_ask = allow_ask
        self.attached_document_ids = attached_document_ids
        self.share_created_at = share_created_at


async def resolve_share(
    session: AsyncSession, *, raw_token: str
) -> ResolvedShare:
    row = await get_by_token_hash(session, token_hash=hash_token(raw_token))
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Share link not found",
        )

    now = datetime.now(UTC)
    if row.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Share link revoked",
        )
    if not is_share_row_active(row, now=now):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Share link expired",
        )

    conversation = await load_conversation_detail(
        session, conversation_id=row.conversation_id
    )
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    owner = await user_repo.get_by_id(session, conversation.user_id)
    if not owner or not owner.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    attached = [
        link.document_id
        for link in (conversation.document_links or [])
        if link.document_id is not None
    ]
    return ResolvedShare(
        conversation_id=conversation.id,
        owner=owner,
        allow_ask=row.allow_ask,
        attached_document_ids=attached,
        share_created_at=row.created_at,
    )


async def get_shared_conversation(
    session: AsyncSession, *, raw_token: str
) -> SharedConversationDetail:
    resolved = await resolve_share(session, raw_token=raw_token)
    conversation = await load_conversation_detail(
        session, conversation_id=resolved.conversation_id
    )
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return SharedConversationDetail(
        id=conversation.id,
        document_id=conversation.document_id,
        title=conversation.title,
        thread_id=conversation.thread_id,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        documents=conversation_documents_public(conversation),
        messages=[
            ConversationMessagePublic.model_validate(message)
            for message in conversation.messages
        ],
        allow_ask=resolved.allow_ask,
        share_created_at=resolved.share_created_at,
    )
