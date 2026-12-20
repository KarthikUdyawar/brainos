# BrainOS — Personal AI Brain with Obsidian

**Local-first Personal AI Knowledge Management System**

Version: 1.0.0  
License: Private / Personal Use

## Vision

A private, local-first AI knowledge management system that uses **Obsidian** as its primary knowledge base and **locally hosted LLMs through Ollama** as its intelligence engine.

- Understands personal knowledge
- Remembers previous conversations
- Searches across documents and notes
- Connects related information
- Answers questions using personal knowledge
- Researches and summarizes information
- Manages knowledge through AI-assisted operations
- Maintains persistent contextual memory

**No mandatory cloud services or paid API dependencies.**

## Quick Start

### Prerequisites

- Docker Engine + Docker Compose
- (Optional) NVIDIA GPU + nvidia-container-toolkit for acceleration
- Existing Obsidian vault (or use the included sample)

### 1. Clone / Extract

```bash
cd BrainOS
cp .env.example .env
```

Edit `.env` and set:

```env
BRAIN_VAULT_DIR=/absolute/path/to/your/obsidian/vault
```

### 2. Start

```bash
make setup
make start
```

Or:

```bash
docker compose up -d --build
```

### 3. Access

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **Health**: http://localhost:8000/health

### 4. Index your vault

```bash
make index
# or
docker compose exec api python -m app.cli vault index
```

### 5. Chat

Open the UI → AI Chat → ask questions about your notes. Sources will be cited with Obsidian-style `[[links]]`.

## Architecture

```
Obsidian Vault → File Watcher → Ingestion Pipeline → Chunking → Embeddings → Qdrant
                                                                      ↓
PostgreSQL ←→ FastAPI ←→ AI Orchestrator ←→ Ollama
     ↑              ↓
   Redis / RabbitMQ / Workers
              ↓
         React UI
```

### Services (Docker Compose)

| Service    | Port  | Purpose                  |
|------------|-------|--------------------------|
| frontend   | 3000  | React UI                 |
| api        | 8000  | FastAPI backend          |
| worker     | -     | Background jobs (ARQ)    |
| postgres   | 5432  | Metadata                 |
| redis      | 6379  | Cache / queues           |
| rabbitmq   | 5672  | Message broker           |
| qdrant     | 6333  | Vector store             |
| ollama     | 11434 | Local LLM runtime        |

## Core Features (MVP)

- ✅ Obsidian vault integration (watch + incremental index)
- ✅ Markdown, PDF, DOCX, TXT ingestion
- ✅ Hybrid search (vector + keyword)
- ✅ RAG with source citations
- ✅ Persistent personal memory (review & approve)
- ✅ Conversation history + streaming
- ✅ Knowledge graph (NetworkX)
- ✅ AI note assistant (preview → approve)
- ✅ Controlled agents (Research, Knowledge, Coding read-only, Task)
- ✅ Background workers + automations
- ✅ Docker Compose, health checks, migrations
- ✅ Backup / restore commands

## Makefile Commands

```bash
make help          # Show all commands
make setup         # Initial setup
make start         # Start all services
make stop          # Stop services
make restart       # Restart
make logs          # Tail logs
make status        # Service status
make test          # Run tests
make lint          # Ruff lint
make format        # Ruff format
make typecheck     # mypy
make migrate       # Alembic upgrade
make index         # Index vault
make backup        # Backup data
make restore       # Restore from backup
make clean         # Clean volumes (careful!)
```

## CLI

```bash
docker compose exec api python -m app.cli status
docker compose exec api python -m app.cli vault index
docker compose exec api python -m app.cli vault sync
docker compose exec api python -m app.cli search "your query"
docker compose exec api python -m app.cli doctor
```

## Configuration

See `.env.example` for all options. Key variables:

- `BRAIN_VAULT_DIR` — path to Obsidian vault
- `LLM_MODEL` — default Ollama model (e.g. `llama3.2:3b`)
- `EMBEDDING_MODEL` — embedding model (e.g. `nomic-embed-text`)
- `CHUNK_SIZE` / `CHUNK_OVERLAP` / `RETRIEVAL_TOP_K`

## Security

- Services bind to localhost by default
- No public registration
- Path traversal protection
- Agents restricted to registered tools only
- No arbitrary shell execution
- Sensitive data kept out of logs

## Development

```bash
# Backend
cd backend
uv sync
uv run pytest
uv run ruff check .
uv run mypy app

# Frontend
cd frontend
npm install
npm run dev
```

## Documentation

- `docs/ARCHITECTURE.md`
- `docs/DESIGN.md`
- `docs/USER_FLOW.md`
- `docs/ROADMAP.md`
- `docs/SECURITY.md`
- `docs/API.md`
- `PRD.md`

## Philosophy

- **Obsidian is the source of truth**
- Local-first by default
- Privacy over convenience
- Human-readable Markdown
- AI content is distinguishable
- Never silently modify or delete notes
- Prefer deterministic operations
- Modular monolith

---

**BrainOS** — Your personal AI brain that keeps Obsidian as the permanent source of truth.
