"""Personal memory service."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.memory import Memory, MemoryCandidate
from app.schemas.memory import MemoryCreate, MemoryUpdate

logger = get_logger(__name__)

CATEGORIES = {
    "profile",
    "preferences",
    "projects",
    "decisions",
    "knowledge",
    "tasks",
    "temporary",
}


class MemoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_memories(
        self, category: str | None = None, status: str = "active"
    ) -> list[Memory]:
        stmt = select(Memory).where(Memory.status == status)
        if category:
            stmt = stmt.where(Memory.category == category)
        stmt = stmt.order_by(Memory.updated_at.desc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create(self, data: MemoryCreate) -> Memory:
        mem = Memory(
            category=data.category,
            content=data.content,
            source_reference=data.source_reference,
            confidence=data.confidence,
            metadata_=data.metadata,
        )
        self.db.add(mem)
        await self.db.commit()
        await self.db.refresh(mem)
        return mem

    async def update(self, memory_id: uuid.UUID, data: MemoryUpdate) -> Memory | None:
        result = await self.db.execute(select(Memory).where(Memory.id == memory_id))
        mem = result.scalar_one_or_none()
        if not mem:
            return None
        if data.category is not None:
            mem.category = data.category
        if data.content is not None:
            mem.content = data.content
        if data.confidence is not None:
            mem.confidence = data.confidence
        if data.status is not None:
            mem.status = data.status
        if data.metadata is not None:
            mem.metadata_ = data.metadata
        await self.db.commit()
        await self.db.refresh(mem)
        return mem

    async def delete(self, memory_id: uuid.UUID) -> bool:
        result = await self.db.execute(select(Memory).where(Memory.id == memory_id))
        mem = result.scalar_one_or_none()
        if not mem:
            return False
        await self.db.delete(mem)
        await self.db.commit()
        return True

    async def get_relevant(self, query: str, limit: int = 5) -> list[str]:
        """Simple keyword-based retrieval of active memories."""
        memories = await self.list_memories()
        query_lower = query.lower()
        scored: list[tuple[float, str]] = []
        for m in memories:
            score = 0.0
            content_lower = m.content.lower()
            for word in query_lower.split():
                if len(word) > 2 and word in content_lower:
                    score += 1.0
            score *= m.confidence
            if score > 0:
                scored.append((score, m.content))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for _, c in scored[:limit]]

    async def create_candidate(
        self,
        content: str,
        category: str,
        source_reference: str | None = None,
        confidence: float = 0.5,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryCandidate:
        # Simple dedup against existing candidates and memories
        existing = await self.list_memories()
        for m in existing:
            if m.content.lower().strip() == content.lower().strip():
                logger.info("duplicate_memory_skipped", content=content[:80])
                # Still create candidate but mark low confidence
                confidence = min(confidence, 0.2)

        cand = MemoryCandidate(
            content=content,
            category=category,
            source_reference=source_reference,
            confidence=confidence,
            metadata_=metadata or {},
        )
        self.db.add(cand)
        await self.db.commit()
        await self.db.refresh(cand)
        return cand

    async def list_candidates(
        self, review_status: str = "pending"
    ) -> list[MemoryCandidate]:
        stmt = (
            select(MemoryCandidate)
            .where(MemoryCandidate.review_status == review_status)
            .order_by(MemoryCandidate.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def approve_candidate(self, candidate_id: uuid.UUID) -> Memory | None:
        result = await self.db.execute(
            select(MemoryCandidate).where(MemoryCandidate.id == candidate_id)
        )
        cand = result.scalar_one_or_none()
        if not cand or cand.review_status != "pending":
            return None
        cand.review_status = "approved"
        mem = Memory(
            category=cand.category,
            content=cand.content,
            source_reference=cand.source_reference,
            confidence=cand.confidence,
            metadata_=cand.metadata_ or {},
        )
        self.db.add(mem)
        await self.db.commit()
        await self.db.refresh(mem)
        return mem

    async def reject_candidate(self, candidate_id: uuid.UUID) -> bool:
        result = await self.db.execute(
            select(MemoryCandidate).where(MemoryCandidate.id == candidate_id)
        )
        cand = result.scalar_one_or_none()
        if not cand:
            return False
        cand.review_status = "rejected"
        await self.db.commit()
        return True
