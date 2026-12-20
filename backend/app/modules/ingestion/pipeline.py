"""Document ingestion pipeline."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.obsidian.parser import (
    discover_markdown_files,
    parse_markdown,
)
from app.integrations.ollama.client import ollama_client
from app.integrations.qdrant.client import qdrant_store
from app.models.document import Document, DocumentChunk
from app.modules.ingestion.chunker import chunk_text

logger = get_logger(__name__)
settings = get_settings()


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def extract_text_from_file(path: Path) -> tuple[str, str, dict[str, Any]]:
    """Return (text, source_type, metadata)."""
    suffix = path.suffix.lower()
    if suffix == ".md":
        return path.read_text(encoding="utf-8", errors="replace"), "markdown", {}
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="replace"), "txt", {}
    if suffix == ".pdf":
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(path)
            pages = [page.get_text() for page in doc]
            doc.close()
            return "\n\n".join(pages), "pdf", {"pages": len(pages)}
        except Exception as e:
            logger.warning("pdf_extract_failed", path=str(path), error=str(e))
            return "", "pdf", {"error": str(e)}
    if suffix in {".docx", ".doc"}:
        try:
            from docx import Document as DocxDocument

            d = DocxDocument(str(path))
            text = "\n".join(p.text for p in d.paragraphs)
            return text, "docx", {}
        except Exception as e:
            logger.warning("docx_extract_failed", path=str(path), error=str(e))
            return "", "docx", {"error": str(e)}
    if suffix in {".html", ".htm"}:
        try:
            from bs4 import BeautifulSoup

            html = path.read_text(encoding="utf-8", errors="replace")
            soup = BeautifulSoup(html, "lxml")
            return soup.get_text(separator="\n"), "html", {}
        except Exception as e:
            return "", "html", {"error": str(e)}
    if suffix == ".json":
        return path.read_text(encoding="utf-8", errors="replace"), "json", {}
    return path.read_text(encoding="utf-8", errors="replace"), "unknown", {}


class IngestionPipeline:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()

    async def index_vault(self, vault_path: str | Path | None = None) -> dict[str, Any]:
        vault = Path(vault_path or self.settings.brain_vault_dir)
        if not vault.exists():
            return {"error": f"Vault not found: {vault}", "indexed": 0}

        files = discover_markdown_files(vault)
        stats = {"indexed": 0, "skipped": 0, "errors": 0, "deleted": 0}

        # Track existing paths
        result = await self.db.execute(select(Document.source_path, Document.content_hash))
        existing = {row[0]: row[1] for row in result.all()}

        seen_paths: set[str] = set()

        for md_path in files:
            try:
                note = parse_markdown(md_path, vault)
                seen_paths.add(note.relative_path)

                if existing.get(note.relative_path) == note.content_hash:
                    stats["skipped"] += 1
                    continue

                await self._index_note(note)
                stats["indexed"] += 1
            except Exception as e:
                logger.exception("index_file_failed", path=str(md_path), error=str(e))
                stats["errors"] += 1

        # Handle deletions
        for path, _ in existing.items():
            if path not in seen_paths and path.endswith(".md"):
                await self._delete_document(path)
                stats["deleted"] += 1

        await self.db.commit()
        logger.info("vault_indexed", **stats)
        return stats

    async def _index_note(self, note: Any) -> Document:
        chunks = chunk_text(
            note.body,
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
        )
        embeddings = [await self._embed(ch.content) for ch in chunks]  # raises before any write

        # Upsert document
        result = await self.db.execute(
            select(Document).where(Document.source_path == note.relative_path)
        )
        doc = result.scalar_one_or_none()

        metadata = {
            "tags": note.tags,
            "links": note.links,
            "headings": note.headings,
            "frontmatter": note.frontmatter,
        }

        if doc:
            # Delete old chunks + vectors
            await qdrant_store.delete_by_document(str(doc.id))
            await self.db.execute(
                delete(DocumentChunk).where(DocumentChunk.document_id == doc.id)
            )
            doc.content_hash = note.content_hash
            doc.title = note.title
            doc.metadata_ = metadata
            doc.status = "indexed"
            from datetime import datetime, timezone

            doc.indexed_at = datetime.now(timezone.utc)
        else:
            from datetime import datetime, timezone

            doc = Document(
                filename=Path(note.relative_path).name,
                source_path=note.relative_path,
                source_type="markdown",
                content_hash=note.content_hash,
                title=note.title,
                metadata_=metadata,
                status="indexed",
                indexed_at=datetime.now(timezone.utc),
            )
            self.db.add(doc)
            await self.db.flush()

        # Chunk + embed
        vectors: list[list[float]] = []
        payloads: list[dict[str, Any]] = []
        point_ids: list[str] = []

        for ch, vec in zip(chunks, embeddings):
            chunk_id = uuid.uuid4()
            emb_id = str(chunk_id)

            db_chunk = DocumentChunk(
                id=chunk_id,
                document_id=doc.id,
                chunk_index=ch.index,
                content=ch.content,
                metadata_={
                    "start_char": ch.start_char,
                    "end_char": ch.end_char,
                    "title": note.title,
                    "tags": note.tags,
                    "source_path": note.relative_path,
                },
                embedding_id=emb_id,
            )
            self.db.add(db_chunk)

            if vec:
                point_ids.append(emb_id)
                vectors.append(vec)
                payloads.append(
                    {
                        "document_id": str(doc.id),
                        "chunk_id": emb_id,
                        "chunk_index": ch.index,
                        "source_path": note.relative_path,
                        "source_type": "markdown",
                        "title": note.title,
                        "tags": note.tags,
                        "content": ch.content[:500],
                    }
                )

        if vectors:
            # Detect vector size from first embedding
            await qdrant_store.ensure_collection(vector_size=len(vectors[0]))
            await qdrant_store.upsert_chunks(point_ids, vectors, payloads)

        await self.db.flush()
        return doc

    @staticmethod
    async def _embed(text: str) -> list[float]:
        vec = await ollama_client.embed(text)
        if not vec:
            raise RuntimeError("empty embedding")
        return vec

    async def _delete_document(self, source_path: str) -> None:
        result = await self.db.execute(
            select(Document).where(Document.source_path == source_path)
        )
        doc = result.scalar_one_or_none()
        if doc:
            await qdrant_store.delete_by_document(str(doc.id))
            await self.db.delete(doc)

    async def ingest_file(self, path: Path, original_name: str | None = None) -> Document:
        text, source_type, extra_meta = extract_text_from_file(path)
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        filename = original_name or path.name
        source_path = f"uploads/{filename}"

        from datetime import datetime, timezone

        doc = Document(
            filename=filename,
            source_path=source_path,
            source_type=source_type,
            content_hash=content_hash,
            title=Path(filename).stem,
            metadata_={**extra_meta},
            status="indexed",
            indexed_at=datetime.now(timezone.utc),
        )
        self.db.add(doc)
        await self.db.flush()

        chunks = chunk_text(
            text,
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
        )

        vectors: list[list[float]] = []
        payloads: list[dict[str, Any]] = []
        point_ids: list[str] = []

        for ch in chunks:
            chunk_id = uuid.uuid4()
            emb_id = str(chunk_id)
            try:
                vec = await ollama_client.embed(ch.content)
            except Exception:
                vec = []

            db_chunk = DocumentChunk(
                id=chunk_id,
                document_id=doc.id,
                chunk_index=ch.index,
                content=ch.content,
                metadata_={
                    "start_char": ch.start_char,
                    "end_char": ch.end_char,
                    "title": doc.title,
                    "source_path": source_path,
                },
                embedding_id=emb_id,
            )
            self.db.add(db_chunk)

            if vec:
                point_ids.append(emb_id)
                vectors.append(vec)
                payloads.append(
                    {
                        "document_id": str(doc.id),
                        "chunk_id": emb_id,
                        "chunk_index": ch.index,
                        "source_path": source_path,
                        "source_type": source_type,
                        "title": doc.title,
                        "content": ch.content[:500],
                    }
                )

        if vectors:
            await qdrant_store.ensure_collection(vector_size=len(vectors[0]))
            await qdrant_store.upsert_chunks(point_ids, vectors, payloads)

        await self.db.commit()
        return doc
