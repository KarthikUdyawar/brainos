"""Obsidian vault endpoints."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import AuthDep
from app.database.session import get_db
from app.integrations.obsidian.parser import discover_markdown_files
from app.modules.ingestion.pipeline import IngestionPipeline

router = APIRouter(prefix="/vault", tags=["vault"])
settings = get_settings()


@router.get("/status")
async def vault_status(_: str = AuthDep) -> dict:
    vault = Path(settings.brain_vault_dir)
    exists = vault.exists() and vault.is_dir()
    file_count = 0
    if exists:
        try:
            file_count = len(discover_markdown_files(vault))
        except Exception:
            pass
    return {
        "connected": exists,
        "path": str(vault),
        "markdown_files": file_count,
        "writable": settings.enable_note_writing,
    }


@router.post("/index")
async def index_vault(
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    pipeline = IngestionPipeline(db)
    stats = await pipeline.index_vault()
    if "error" in stats:
        raise HTTPException(status_code=400, detail=stats["error"])
    return {"status": "ok", **stats}


@router.get("/files")
async def list_files(_: str = AuthDep) -> dict:
    vault = Path(settings.brain_vault_dir)
    if not vault.exists():
        raise HTTPException(status_code=404, detail="Vault not found")
    files = discover_markdown_files(vault)
    return {
        "files": [
            {
                "path": str(f.relative_to(vault)),
                "name": f.name,
                "size": f.stat().st_size,
            }
            for f in files[:500]
        ],
        "total": len(files),
    }
