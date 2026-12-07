from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.analysis.schemas import ConversationDetail


class ConversationShareCreateResponse(BaseModel):
    conversation_id: UUID
    token: str
    path: str
    allow_ask: bool = True
    created_at: datetime


class ConversationShareStatus(BaseModel):
    conversation_id: UUID
    active: bool
    allow_ask: bool = False
    created_at: datetime | None = None


class SharedConversationDetail(ConversationDetail):
    allow_ask: bool = True
    share_created_at: datetime | None = None
