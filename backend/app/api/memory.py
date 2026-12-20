"""Memory endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthDep
from app.database.session import get_db
from app.modules.memory.service import MemoryService
from app.schemas.memory import (
    MemoryCandidateRead,
    MemoryCreate,
    MemoryRead,
    MemoryUpdate,
)

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("", response_model=list[MemoryRead])
async def list_memories(
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> list:
    svc = MemoryService(db)
    return await svc.list_memories(category=category)


@router.post("", response_model=MemoryRead)
async def create_memory(
    data: MemoryCreate,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> object:
    svc = MemoryService(db)
    return await svc.create(data)


@router.get("/candidates", response_model=list[MemoryCandidateRead])
async def list_candidates(
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> list:
    svc = MemoryService(db)
    return await svc.list_candidates()


@router.post("/candidates/{candidate_id}/approve", response_model=MemoryRead)
async def approve_candidate(
    candidate_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> object:
    svc = MemoryService(db)
    mem = await svc.approve_candidate(candidate_id)
    if not mem:
        raise HTTPException(status_code=404, detail="Candidate not found or already reviewed")
    return mem


@router.post("/candidates/{candidate_id}/reject")
async def reject_candidate(
    candidate_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    svc = MemoryService(db)
    ok = await svc.reject_candidate(candidate_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return {"status": "rejected"}


@router.get("/{memory_id}", response_model=MemoryRead)
async def get_memory(
    memory_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> object:
    svc = MemoryService(db)
    memories = await svc.list_memories()
    for m in memories:
        if m.id == memory_id:
            return m
    raise HTTPException(status_code=404, detail="Memory not found")


@router.patch("/{memory_id}", response_model=MemoryRead)
async def update_memory(
    memory_id: uuid.UUID,
    data: MemoryUpdate,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> object:
    svc = MemoryService(db)
    mem = await svc.update(memory_id, data)
    if not mem:
        raise HTTPException(status_code=404, detail="Memory not found")
    return mem


@router.delete("/{memory_id}")
async def delete_memory(
    memory_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    svc = MemoryService(db)
    ok = await svc.delete(memory_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"status": "deleted"}
