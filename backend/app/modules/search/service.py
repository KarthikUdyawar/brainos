"""Hybrid search service."""

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.ollama.client import ollama_client
from app.integrations.qdrant.client import qdrant_store
from app.models.document import Document, DocumentChunk
from app.schemas.document import SearchRequest, SearchResponse, SearchResult

logger = get_logger(__name__)
settings = get_settings()


class SearchService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def search(self, req: SearchRequest) -> SearchResponse:
        if req.mode in ("vector", "hybrid"):
            try:
                vector_results = await self._vector_search(req)
            except Exception:
                if req.mode == "vector":
                    raise
                vector_results = []
        else:
            vector_results = []

        if req.mode in ("keyword", "hybrid"):
            keyword_results = await self._keyword_search(req)
        else:
            keyword_results = []

        # Merge & dedupe
        seen: set[str] = set()
        merged: list[SearchResult] = []

        for r in vector_results + keyword_results:
            key = f"{r.document_id}:{r.chunk_index}"
            if key not in seen:
                seen.add(key)
                merged.append(r)

        # Sort by score descending
        merged.sort(key=lambda x: x.score, reverse=True)
        merged = merged[: req.top_k]

        return SearchResponse(query=req.query, results=merged, total=len(merged))

    async def _vector_search(self, req: SearchRequest) -> list[SearchResult]:
        try:
            query_vec = await ollama_client.embed(req.query)
            if not query_vec:
                return []

            filters: dict[str, Any] = {}
            if req.source_types:
                filters["source_type"] = req.source_types
            if req.tags:
                filters["tags"] = req.tags

            hits = await qdrant_store.search(
                query_vector=query_vec,
                top_k=req.top_k * 2,
                filters=filters or None,
            )

            results: list[SearchResult] = []
            for hit in hits:
                payload = hit["payload"]
                if req.path_prefix and not payload.get("source_path", "").startswith(
                    req.path_prefix
                ):
                    continue
                results.append(
                    SearchResult(
                        document_id=payload.get("document_id", ""),
                        title=payload.get("title"),
                        source_path=payload.get("source_path", ""),
                        source_type=payload.get("source_type", ""),
                        snippet=payload.get("content", "")[:400],
                        score=float(hit["score"]),
                        metadata={"tags": payload.get("tags", [])},
                        chunk_index=payload.get("chunk_index"),
                    )
                )
            return results
        except Exception as e:
            logger.warning("vector_search_failed", error=str(e))
            raise

    async def _keyword_search(self, req: SearchRequest) -> list[SearchResult]:
        try:
            q = f"%{req.query}%"
            stmt = (
                select(DocumentChunk, Document)
                .join(Document, DocumentChunk.document_id == Document.id)
                .where(
                    or_(
                        DocumentChunk.content.ilike(q),
                        Document.title.ilike(q),
                        Document.filename.ilike(q),
                    )
                )
                .limit(req.top_k * 2)
            )
            if req.source_types:
                stmt = stmt.where(Document.source_type.in_(req.source_types))
            if req.path_prefix:
                stmt = stmt.where(Document.source_path.startswith(req.path_prefix))

            rows = (await self.db.execute(stmt)).all()
            results: list[SearchResult] = []
            for chunk, doc in rows:
                # Simple relevance score based on occurrence count
                score = 0.5 + min(0.4, chunk.content.lower().count(req.query.lower()) * 0.1)
                results.append(
                    SearchResult(
                        document_id=doc.id,
                        title=doc.title,
                        source_path=doc.source_path,
                        source_type=doc.source_type,
                        snippet=chunk.content[:400],
                        score=score,
                        metadata=doc.metadata_ or {},
                        chunk_index=chunk.chunk_index,
                    )
                )
            return results
        except Exception as e:
            logger.warning("keyword_search_failed", error=str(e))
            return []
