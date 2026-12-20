"""Health check endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from app import __version__
from app.database.session import AsyncSessionLocal
from app.integrations.ollama.client import ollama_client
from app.integrations.qdrant.client import qdrant_store
from app.schemas.common import DependencyStatus, HealthDependenciesResponse, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=__version__,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/health/ready")
async def ready() -> dict[str, str]:
    return {"status": "ready"}


@router.get("/health/dependencies", response_model=HealthDependenciesResponse)
async def dependencies() -> HealthDependenciesResponse:
    deps: list[DependencyStatus] = []

    # PostgreSQL
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        deps.append(DependencyStatus(name="postgres", status="ok"))
    except Exception as e:
        deps.append(DependencyStatus(name="postgres", status="error", detail=str(e)))

    # Qdrant
    try:
        ok = await qdrant_store.is_healthy()
        deps.append(
            DependencyStatus(name="qdrant", status="ok" if ok else "error")
        )
    except Exception as e:
        deps.append(DependencyStatus(name="qdrant", status="error", detail=str(e)))

    # Ollama
    try:
        ok = await ollama_client.is_healthy()
        deps.append(
            DependencyStatus(name="ollama", status="ok" if ok else "error")
        )
    except Exception as e:
        deps.append(DependencyStatus(name="ollama", status="error", detail=str(e)))

    overall = "ok" if all(d.status == "ok" for d in deps) else "degraded"
    return HealthDependenciesResponse(status=overall, dependencies=deps)
