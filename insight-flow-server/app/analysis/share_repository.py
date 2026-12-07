from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.analysis.models import Conversation, ConversationDocument
from app.analysis.share_models import ConversationShare
from app.documents.models import Document


async def revoke_active_for_conversation(
    session: AsyncSession, *, conversation_id: UUID
) -> None:
    now = datetime.now(UTC)
    await session.execute(
        update(ConversationShare)
        .where(
            ConversationShare.conversation_id == conversation_id,
            ConversationShare.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


async def create_share(
    session: AsyncSession,
    *,
    conversation_id: UUID,
    created_by: UUID,
    token_hash: str,
    allow_ask: bool = True,
    expires_at: datetime | None = None,
) -> ConversationShare:
    """Mint a new share row. Does not revoke prior links for this conversation."""
    row = ConversationShare(
        id=uuid4(),
        conversation_id=conversation_id,
        created_by=created_by,
        token_hash=token_hash,
        allow_ask=allow_ask,
        expires_at=expires_at,
    )
    session.add(row)
    await session.flush()
    return row


async def get_by_token_hash(
    session: AsyncSession, *, token_hash: str
) -> ConversationShare | None:
    """Any share row for this hash (active, revoked, or expired)."""
    result = await session.execute(
        select(ConversationShare).where(ConversationShare.token_hash == token_hash)
    )
    return result.scalar_one_or_none()


def is_share_row_active(row: ConversationShare, *, now: datetime | None = None) -> bool:
    current = now or datetime.now(UTC)
    if row.revoked_at is not None:
        return False
    if row.expires_at is not None and row.expires_at <= current:
        return False
    return True


async def get_active_by_hash(
    session: AsyncSession, *, token_hash: str
) -> ConversationShare | None:
    row = await get_by_token_hash(session, token_hash=token_hash)
    if row is None or not is_share_row_active(row):
        return None
    return row


async def get_active_for_conversation(
    session: AsyncSession, *, conversation_id: UUID
) -> ConversationShare | None:
    now = datetime.now(UTC)
    result = await session.execute(
        select(ConversationShare)
        .where(
            ConversationShare.conversation_id == conversation_id,
            ConversationShare.revoked_at.is_(None),
        )
        .order_by(ConversationShare.created_at.desc())
    )
    for row in result.scalars().all():
        if is_share_row_active(row, now=now):
            return row
    return None


async def load_conversation_detail(
    session: AsyncSession, *, conversation_id: UUID
) -> Conversation | None:
    result = await session.execute(
        select(Conversation)
        .options(
            selectinload(Conversation.messages),
            selectinload(Conversation.document_links)
            .selectinload(ConversationDocument.document)
            .selectinload(Document.columns),
        )
        .where(Conversation.id == conversation_id)
    )
    return result.scalar_one_or_none()
