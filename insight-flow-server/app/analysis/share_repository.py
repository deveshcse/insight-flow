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
    await revoke_active_for_conversation(
        session, conversation_id=conversation_id
    )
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


async def get_active_by_hash(
    session: AsyncSession, *, token_hash: str
) -> ConversationShare | None:
    now = datetime.now(UTC)
    result = await session.execute(
        select(ConversationShare).where(
            ConversationShare.token_hash == token_hash,
            ConversationShare.revoked_at.is_(None),
        )
    )
    row = result.scalar_one_or_none()
    if row is None:
        return None
    if row.expires_at is not None and row.expires_at <= now:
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
    row = result.scalars().first()
    if row is None:
        return None
    if row.expires_at is not None and row.expires_at <= now:
        return None
    return row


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
