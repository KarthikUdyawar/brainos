"""Text chunking engine with overlap."""

from dataclasses import dataclass


@dataclass
class Chunk:
    index: int
    content: str
    start_char: int
    end_char: int


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[Chunk]:
    """Split text into overlapping chunks, preferring paragraph boundaries."""
    if not text or not text.strip():
        return []

    text = text.strip()
    if len(text) <= chunk_size:
        return [Chunk(index=0, content=text, start_char=0, end_char=len(text))]

    chunks: list[Chunk] = []
    start = 0
    index = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        # Prefer breaking at paragraph or sentence boundary
        if end < len(text):
            # Look for paragraph break
            para = text.rfind("\n\n", start, end)
            if para > start + chunk_size // 3:
                end = para + 2
            else:
                # Sentence boundary
                for sep in [". ", "! ", "? ", "\n"]:
                    pos = text.rfind(sep, start, end)
                    if pos > start + chunk_size // 3:
                        end = pos + len(sep)
                        break

        content = text[start:end].strip()
        if content:
            chunks.append(
                Chunk(index=index, content=content, start_char=start, end_char=end)
            )
            index += 1

        if end >= len(text):
            break

        # Overlap
        start = max(start + 1, end - chunk_overlap)

    return chunks
