"""Memory schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema


class MemoryCreate(BaseSchema):
    category: str
    content: str
    source_reference: str | None = None
    confidence: float = 0.8
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryUpdate(BaseSchema):
    category: str | None = None
    content: str | None = None
    confidence: float | None = None
    status: str | None = None
    metadata: dict[str, Any] | None = None


class MemoryRead(BaseSchema):
    id: UUID
    category: str
    content: str
    source_reference: str | None = None
    confidence: float
    status: str
    metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata_")
    expires_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class MemoryCandidateRead(BaseSchema):
    id: UUID
    content: str
    category: str
    source_reference: str | None = None
    confidence: float
    review_status: str
    metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata_")
    created_at: datetime
