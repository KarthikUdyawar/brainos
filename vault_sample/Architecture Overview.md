---
title: Architecture Overview
tags: [architecture, brainos]
---

# Architecture Overview

BrainOS is a **modular monolith** deployed with Docker Compose.

## Components

| Component | Technology | Role |
|-----------|------------|------|
| Frontend | React + Tailwind | Desktop-first UI |
| API | FastAPI | REST + SSE streaming |
| Worker | ARQ / Python | Background jobs |
| PostgreSQL | Metadata, conversations, memory |
| Qdrant | Vector embeddings |
| Redis | Cache / job queue |
| Ollama | Local LLM + embeddings |

## Data Flow

1. **Ingestion**: Vault watcher / manual index → parse Markdown → chunk → embed → Qdrant + PostgreSQL
2. **Query**: User question → hybrid search → top-k chunks → prompt construction → Ollama → cited answer
3. **Memory**: Conversations may produce candidates → user reviews → permanent memories

## Design Principles

- Obsidian is the source of truth
- Never silently modify notes
- AI-generated content is distinguishable
- Local-first, privacy over convenience
- Prefer deterministic operations

Related: [[Welcome]] · [[Sample Project Notes]]
