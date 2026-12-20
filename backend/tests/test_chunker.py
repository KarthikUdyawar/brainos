"""Unit tests for text chunker."""

from app.modules.ingestion.chunker import chunk_text


def test_empty_text():
    assert chunk_text("") == []
    assert chunk_text("   ") == []


def test_short_text():
    chunks = chunk_text("Hello world", chunk_size=100)
    assert len(chunks) == 1
    assert chunks[0].content == "Hello world"
    assert chunks[0].index == 0


def test_chunking_with_overlap():
    text = "A" * 2500
    chunks = chunk_text(text, chunk_size=1000, chunk_overlap=100)
    assert len(chunks) >= 2
    assert all(c.content for c in chunks)
    # Indices sequential
    for i, c in enumerate(chunks):
        assert c.index == i


def test_paragraph_boundary():
    text = "First paragraph.\n\nSecond paragraph is longer and should be preferred as break point.\n\nThird."
    chunks = chunk_text(text, chunk_size=60, chunk_overlap=10)
    assert len(chunks) >= 1
