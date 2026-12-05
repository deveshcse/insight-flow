"""Compatibility shim — prefer ``app.analysis.models``."""

from app.analysis.models import (
    Conversation,
    ConversationDocument,
    ConversationMessage,
)

__all__ = ["Conversation", "ConversationDocument", "ConversationMessage"]
