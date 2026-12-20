"""Document schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema


class DocumentBase(BaseSchema):
    filename: str
    source_path: str
    source_type: str
    title: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata_")


class DocumentCreate(BaseSchema):
    filename: str
    source_path: str
    source_type: str
    content_hash: str
    title: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentRead(DocumentBase):
    id: UUID
    content_hash: str
    status: str
    indexed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DocumentChunkRead(BaseSchema):
    id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata_")
    embedding_id: str | None = None


class SearchRequest(BaseSchema):
    query: str
    top_k: int = 5
    source_types: list[str] | None = None
    tags: list[str] | None = None
    path_prefix: str | None = None
    mode: str = "hybrid"  # hybrid | vector | keyword


class SearchResult(BaseSchema):
    document_id: UUID
    title: str | None
    source_path: str
    source_type: str
    snippet: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)
    chunk_index: int | None = None


class SearchResponse(BaseSchema):
    query: str
    results: list[SearchResult]
    total: int
