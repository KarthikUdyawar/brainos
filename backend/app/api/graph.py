"""Knowledge graph endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthDep
from app.database.session import get_db
from app.models.document import Document
from app.models.graph import KnowledgeRelationship

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("")
async def get_graph(
    limit: int = 200,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    docs = (
        await db.execute(select(Document).limit(limit))
    ).scalars().all()
    rels = (
        await db.execute(select(KnowledgeRelationship).limit(limit * 2))
    ).scalars().all()

    nodes = [
        {
            "id": str(d.id),
            "label": d.title or d.filename,
            "path": d.source_path,
            "type": d.source_type,
            "tags": (d.metadata_ or {}).get("tags", []),
        }
        for d in docs
    ]
    edges = [
        {
            "source": str(r.source_document_id),
            "target": str(r.target_document_id),
            "type": r.relationship_type,
            "confidence": r.confidence,
        }
        for r in rels
    ]

    # Also extract links from document metadata for graph edges
    path_to_id = {d.source_path: str(d.id) for d in docs}
    title_to_id = {(d.title or d.filename).lower(): str(d.id) for d in docs}

    for d in docs:
        links = (d.metadata_ or {}).get("links", [])
        for link in links:
            target_id = path_to_id.get(link) or path_to_id.get(f"{link}.md")
            if not target_id:
                target_id = title_to_id.get(link.lower())
            if target_id and target_id != str(d.id):
                edges.append(
                    {
                        "source": str(d.id),
                        "target": target_id,
                        "type": "wikilink",
                        "confidence": 1.0,
                    }
                )

    return {"nodes": nodes, "edges": edges}


@router.post("/rebuild")
async def rebuild_graph(
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    """Rebuild relationships from document metadata links."""
    docs = (await db.execute(select(Document))).scalars().all()
    path_to_id = {d.source_path: d.id for d in docs}
    title_to_id = {(d.title or "").lower(): d.id for d in docs if d.title}

    # Clear existing link-sourced relationships
    existing = (
        await db.execute(
            select(KnowledgeRelationship).where(
                KnowledgeRelationship.source == "link"
            )
        )
    ).scalars().all()
    for r in existing:
        await db.delete(r)

    created = 0
    for d in docs:
        links = (d.metadata_ or {}).get("links", [])
        for link in links:
            target = path_to_id.get(link) or path_to_id.get(f"{link}.md")
            if not target:
                target = title_to_id.get(link.lower())
            if target and target != d.id:
                rel = KnowledgeRelationship(
                    source_document_id=d.id,
                    target_document_id=target,
                    relationship_type="wikilink",
                    confidence=1.0,
                    source="link",
                )
                db.add(rel)
                created += 1

    await db.commit()
    return {"status": "ok", "relationships_created": created}
