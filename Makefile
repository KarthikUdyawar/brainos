.PHONY: help setup start stop restart logs status test lint format typecheck security migrate index backup restore clean doctor pull-models

COMPOSE = docker compose
API = $(COMPOSE) exec api

help:
	@echo "BrainOS — Personal AI Brain"
	@echo ""
	@echo "  make setup         Initial setup (copy .env, pull images)"
	@echo "  make start         Start all services"
	@echo "  make stop          Stop all services"
	@echo "  make restart       Restart all services"
	@echo "  make logs          Tail logs"
	@echo "  make status        Show service status"
	@echo "  make test          Run backend tests"
	@echo "  make lint          Ruff lint"
	@echo "  make format        Ruff format"
	@echo "  make typecheck     mypy"
	@echo "  make security      Bandit security scan"
	@echo "  make migrate       Run Alembic migrations"
	@echo "  make index         Index Obsidian vault"
	@echo "  make backup        Backup data volumes"
	@echo "  make restore       Restore from latest backup"
	@echo "  make clean         Stop and remove volumes (DANGEROUS)"
	@echo "  make doctor        Run system diagnostics"
	@echo "  make pull-models   Pull default Ollama models"

setup:
	@test -f .env || cp .env.example .env
	@echo "→ .env ready (edit BRAIN_VAULT_DIR / HOST_VAULT_DIR)"
	$(COMPOSE) pull
	@echo "→ Setup complete. Run 'make start' then 'make pull-models'"

start:
	$(COMPOSE) up -d --build
	@echo "→ Waiting for services..."
	@sleep 8
	@echo "→ Frontend: http://localhost:3000"
	@echo "→ API Docs:  http://localhost:8000/docs"

stop:
	$(COMPOSE) down

restart:
	$(COMPOSE) restart

logs:
	$(COMPOSE) logs -f --tail=100

status:
	$(COMPOSE) ps
	@echo ""
	@curl -sf http://localhost:8000/health 2>/dev/null | python3 -m json.tool || echo "API not ready"

test:
	$(API) pytest -v --tb=short

lint:
	$(API) ruff check app worker

format:
	$(API) ruff format app worker

typecheck:
	$(API) mypy app --ignore-missing-imports

security:
	$(API) bandit -r app -ll

migrate:
	$(API) alembic upgrade head

index:
	$(API) python -m app.cli vault index

backup:
	@mkdir -p backups
	@ts=$$(date +%Y%m%d_%H%M%S); \
	echo "Backing up to backups/brain_$$ts..."; \
	docker run --rm -v brainos_postgres_data:/pg -v $$(pwd)/backups:/backup alpine \
	  tar czf /backup/postgres_$$ts.tar.gz -C /pg .; \
	docker run --rm -v brainos_qdrant_data:/qd -v $$(pwd)/backups:/backup alpine \
	  tar czf /backup/qdrant_$$ts.tar.gz -C /qd .; \
	echo "→ Backup complete: backups/*_$$ts.tar.gz"

restore:
	@echo "Restore not fully automated — see docs. Place tarballs in backups/ and extract manually into volumes."

clean:
	@echo "This will DESTROY all data volumes. Ctrl+C to cancel..."
	@sleep 5
	$(COMPOSE) down -v

doctor:
	$(API) python -m app.cli doctor

pull-models:
	@echo "Pulling default models (this may take a while)..."
	docker compose exec ollama ollama pull llama3.2:3b || true
	docker compose exec ollama ollama pull nomic-embed-text || true
	@echo "→ Models ready"
