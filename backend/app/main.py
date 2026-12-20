"""BrainOS FastAPI application."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import agents, conversations, documents, graph, health, memory, search, vault
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.database.session import init_db

setup_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("starting_brainos", version=__version__)
    try:
        await init_db()
        logger.info("database_initialized")
    except Exception as e:
        logger.warning("database_init_deferred", error=str(e))
    yield
    logger.info("shutting_down_brainos")


app = FastAPI(
    title="BrainOS",
    description="Personal AI Brain with Obsidian — local-first knowledge management",
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers under /api/v1
API_PREFIX = "/api/v1"
app.include_router(health.router)
app.include_router(vault.router, prefix=API_PREFIX)
app.include_router(documents.router, prefix=API_PREFIX)
app.include_router(search.router, prefix=API_PREFIX)
app.include_router(conversations.router, prefix=API_PREFIX)
app.include_router(memory.router, prefix=API_PREFIX)
app.include_router(agents.router, prefix=API_PREFIX)
app.include_router(graph.router, prefix=API_PREFIX)


@app.get("/")
async def root() -> dict:
    return {
        "name": "BrainOS",
        "version": __version__,
        "docs": "/docs",
        "health": "/health",
    }
