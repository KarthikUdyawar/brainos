from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.modules.ingestion import pipeline


async def test_embed_failure_touches_nothing(monkeypatch):
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.flush = AsyncMock()
    monkeypatch.setattr(
        pipeline, "ollama_client",
        SimpleNamespace(embed=AsyncMock(side_effect=ConnectionError("down"))),
    )
    q = MagicMock()
    q.delete_by_document = AsyncMock()
    monkeypatch.setattr(pipeline, "qdrant_store", q)
    note = SimpleNamespace(
        relative_path="a.md", body="hello world", title="a", tags=[], links=[],
        headings=[], frontmatter={}, content_hash="h",
    )

    with pytest.raises(ConnectionError):
        await pipeline.IngestionPipeline(db)._index_note(note)

    db.add.assert_not_called()
    db.execute.assert_not_awaited()
    q.delete_by_document.assert_not_awaited()
    

async def test_reindex_existing_doc_does_not_lazy_load_chunks(monkeypatch):
    class Doc:
        id = "d1"

        @property
        def chunks(self):
            raise RuntimeError("lazy load in async")

    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: Doc()))
    db.flush = AsyncMock()
    monkeypatch.setattr(
        pipeline, "ollama_client",
        SimpleNamespace(embed=AsyncMock(return_value=[0.1, 0.2])),
    )
    q = MagicMock()
    q.delete_by_document = AsyncMock()
    q.ensure_collection = AsyncMock()
    q.upsert_chunks = AsyncMock()
    monkeypatch.setattr(pipeline, "qdrant_store", q)
    note = SimpleNamespace(
        relative_path="a.md", body="hello world", title="a", tags=[], links=[],
        headings=[], frontmatter={}, content_hash="h2",
    )

    await pipeline.IngestionPipeline(db)._index_note(note)

    q.upsert_chunks.assert_awaited_once()
