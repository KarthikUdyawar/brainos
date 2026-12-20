"""Conversation schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema


class MessageCreate(BaseSchema):
    content: str
    role: str = "user"
    metadata: dict[str, Any] = Field(default_factory=dict)


class MessageRead(BaseSchema):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata_")
    created_at: datetime


class ConversationCreate(BaseSchema):
    title: str = "New Conversation"
    mode: str = "general"


class ConversationRead(BaseSchema):
    id: UUID
    title: str
    mode: str
    metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata_")
    created_at: datetime
    updated_at: datetime
    message_count: int | None = None


class ConversationDetail(ConversationRead):
    messages: list[MessageRead] = Field(default_factory=list)


class ChatRequest(BaseSchema):
    content: str
    stream: bool = True
    model: str | None = None
    use_memory: bool = True
    use_rag: bool = True


class ChatResponse(BaseSchema):
    message: MessageRead
    sources: list[dict[str, Any]] = Field(default_factory=list)
