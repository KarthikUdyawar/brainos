from unittest.mock import AsyncMock, MagicMock

from qdrant_client import AsyncQdrantClient

from app.integrations.qdrant.client import QdrantStore


def make_store(client):
    s = QdrantStore()
    s._client = client
    return s


async def test_search_uses_query_points():
    client = MagicMock(spec=AsyncQdrantClient)  # spec: no .search in 1.20
    client.query_points = AsyncMock(
        return_value=MagicMock(points=[MagicMock(id="a", score=0.9, payload={"k": 1})])
    )
    hits = await make_store(client).search([0.1, 0.2, 0.3], top_k=2)
    assert hits == [{"id": "a", "score": 0.9, "payload": {"k": 1}}]


async def test_delete_by_document_noop_when_collection_missing():
    client = MagicMock(spec=AsyncQdrantClient)
    client.collection_exists = AsyncMock(return_value=False)
    client.delete = AsyncMock()
    await make_store(client).delete_by_document("d1")
    client.delete.assert_not_awaited()
