"""Retrieval-Augmented Generation engine."""

from __future__ import annotations

from typing import Any, AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.ollama.client import ollama_client
from app.modules.search.service import SearchService
from app.schemas.document import SearchRequest

logger = get_logger(__name__)
settings = get_settings()

SYSTEM_PROMPTS = {
    "general": (
        "You are BrainOS, a personal AI assistant with access to the user's Obsidian knowledge base. "
        "Answer questions using the provided context. Always cite sources using [[path]] format. "
        "If the context does not contain relevant information, say so clearly. "
        "Never fabricate sources."
    ),
    "knowledge": (
        "You are a knowledge assistant specialized in exploring and connecting ideas from the user's notes. "
        "Use the provided context and cite sources with [[path]]. Prefer precise, structured answers."
    ),
    "research": (
        "You are a research assistant. Synthesize information from the provided sources. "
        "Compare viewpoints when available. Cite every claim with [[path]]."
    ),
    "coding": (
        "You are a coding assistant with access to the user's project notes and documentation. "
        "Provide accurate technical answers and cite sources with [[path]]."
    ),
    "document": (
        "You are a document analysis assistant. Answer based strictly on the provided document context. "
        "Cite sources with [[path]]."
    ),
}


class RAGEngine:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.search = SearchService(db)

    async def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        mode: str = "hybrid",
    ) -> list[dict[str, Any]]:
        top_k = top_k or settings.retrieval_top_k
        resp = await self.search.search(
            SearchRequest(query=query, top_k=top_k, mode=mode)
        )
        return [
            {
                "title": r.title,
                "source_path": r.source_path,
                "snippet": r.snippet,
                "score": r.score,
                "document_id": str(r.document_id),
            }
            for r in resp.results
        ]

    def _build_context(self, chunks: list[dict[str, Any]]) -> str:
        parts = []
        for i, c in enumerate(chunks, 1):
            path = c.get("source_path", "unknown")
            title = c.get("title") or path
            parts.append(f"[{i}] [[{path}]] — {title}\n{c.get('snippet', '')}")
        return "\n\n---\n\n".join(parts)

    def _build_prompt(
        self,
        query: str,
        context: str,
        history: list[dict[str, str]] | None = None,
        memories: list[str] | None = None,
    ) -> str:
        parts = []
        if memories:
            parts.append("## Relevant Memories\n" + "\n".join(f"- {m}" for m in memories))
        if context:
            parts.append("## Retrieved Knowledge\n" + context)
        if history:
            hist = "\n".join(
                f"{m['role'].upper()}: {m['content']}" for m in history[-6:]
            )
            parts.append("## Conversation History\n" + hist)
        parts.append(f"## Question\n{query}")
        parts.append(
            "Answer based on the knowledge above. Cite sources as [[path]]. "
            "If insufficient information, say so."
        )
        return "\n\n".join(parts)

    async def answer(
        self,
        query: str,
        mode: str = "general",
        history: list[dict[str, str]] | None = None,
        memories: list[str] | None = None,
        model: str | None = None,
        use_rag: bool = True,
    ) -> tuple[str, list[dict[str, Any]]]:
        sources: list[dict[str, Any]] = []
        context = ""
        if use_rag:
            sources = await self.retrieve(query)
            context = self._build_context(sources)

        system = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["general"])
        prompt = self._build_prompt(query, context, history, memories)
        answer = await ollama_client.generate(
            prompt=prompt, model=model, system=system, temperature=0.5
        )
        return answer, sources

    async def answer_stream(
        self,
        query: str,
        mode: str = "general",
        history: list[dict[str, str]] | None = None,
        memories: list[str] | None = None,
        model: str | None = None,
        use_rag: bool = True,
    ) -> AsyncIterator[tuple[str, list[dict[str, Any]] | None]]:
        """Yield (token, sources_or_none). Sources sent once at the end as ( '', sources )."""
        sources: list[dict[str, Any]] = []
        context = ""
        if use_rag:
            sources = await self.retrieve(query)
            context = self._build_context(sources)

        system = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["general"])
        prompt = self._build_prompt(query, context, history, memories)

        async for token in ollama_client.generate_stream(
            prompt=prompt, model=model, system=system, temperature=0.5
        ):
            yield token, None

        yield "", sources
