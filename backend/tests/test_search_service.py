from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.modules.search import service
from app.schemas.document import SearchRequest


async def test_vector_mode_failure_is_not_silent(monkeypatch):
    monkeypatch.setattr(service, "ollama_client", SimpleNamespace(embed=AsyncMock(return_value=[0.1, 0.2])))
    q = MagicMock()
    q.search = AsyncMock(side_effect=RuntimeError("qdrant down"))
    monkeypatch.setattr(service, "qdrant_store", q)

    with pytest.raises(RuntimeError):
        await service.SearchService(MagicMock()).search(SearchRequest(query="x", mode="vector"))
        