# BrainOS Architecture

## Overview

Modular monolith with separate containers for API, frontend, and worker.

```
Obsidian Vault → File Watcher → Ingestion → Chunking → Embeddings → Qdrant
                                                                    ↓
PostgreSQL ←→ FastAPI ←→ AI Orchestrator ←→ Ollama
     ↑              ↓
   Redis / RabbitMQ / Workers
              ↓
         React UI
```

## Modules

- **ingestion** — Markdown/PDF/DOCX parsing, chunking, embedding
- **search** — Hybrid vector + keyword search
- **rag** — Retrieval-augmented generation with citations
- **memory** — Persistent personal memory with review workflow
- **conversations** — Chat history + streaming
- **knowledge_graph** — NetworkX / relationship extraction from wiki-links
- **agents** — Controlled tool-based agents
- **automation** — Scheduled jobs

## Key Constraints

- Domain logic independent of FastAPI
- SQLAlchemy 2.x + Alembic
- Pydantic v2
- Async where appropriate
- No silent note modification
