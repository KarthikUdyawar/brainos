"""Document management endpoints."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import AuthDep
from app.database.session import get_db
from app.models.document import Document
from app.modules.ingestion.pipeline import IngestionPipeline
from app.schemas.document import DocumentRead

router = APIRouter(prefix="/documents", tags=["documents"])
settings = get_settings()


@router.get("", response_model=list[DocumentRead])
async def list_documents(
    skip: int = 0,
    limit: int = 50,
    source_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> list[Document]:
    stmt = select(Document).order_by(Document.updated_at.desc()).offset(skip).limit(limit)
    if source_type:
        stmt = stmt.where(Document.source_type == source_type)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/stats")
async def document_stats(
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    total = await db.scalar(select(func.count()).select_from(Document))
    by_type = await db.execute(
        select(Document.source_type, func.count()).group_by(Document.source_type)
    )
    return {
        "total": total or 0,
        "by_type": {row[0]: row[1] for row in by_type.all()},
    }


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> Document:
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.post("/upload", response_model=DocumentRead)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> Document:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename")

    data_dir = Path(settings.brain_data_dir) / "uploads"
    data_dir.mkdir(parents=True, exist_ok=True)

    dest = data_dir / file.filename
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    dest.write_bytes(content)
    pipeline = IngestionPipeline(db)
    doc = await pipeline.ingest_file(dest, original_name=file.filename)
    return doc


@router.delete("/{document_id}")
async def delete_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    from app.integrations.qdrant.client import qdrant_store

    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await qdrant_store.delete_by_document(str(doc.id))
    await db.delete(doc)
    await db.commit()
    return {"status": "deleted", "id": str(document_id)}
