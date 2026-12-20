"""Shared Pydantic schemas."""

from datetime import datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class HealthResponse(BaseSchema):
    status: str
    version: str
    timestamp: datetime


class DependencyStatus(BaseSchema):
    name: str
    status: str
    detail: str | None = None


class HealthDependenciesResponse(BaseSchema):
    status: str
    dependencies: list[DependencyStatus]


class PaginatedResponse(BaseSchema, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


class MessageResponse(BaseSchema):
    message: str
    detail: Any | None = None


class ErrorResponse(BaseSchema):
    error: str
    detail: str | None = None
