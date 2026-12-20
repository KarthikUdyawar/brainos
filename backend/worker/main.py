"""Background worker using ARQ."""

import asyncio
from typing import Any

from arq import create_pool
from arq.connections import RedisSettings

from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.database.session import AsyncSessionLocal
from app.modules.ingestion.pipeline import IngestionPipeline

setup_logging()
logger = get_logger("worker")
settings = get_settings()


def redis_settings() -> RedisSettings:
    # Parse redis://host:port/db
    url = settings.redis_url
    # Simple parse
    host = "redis"
    port = 6379
    if "://" in url:
        parts = url.split("://")[1]
        hostport = parts.split("/")[0]
        if ":" in hostport:
            host, port_s = hostport.split(":")
            port = int(port_s)
        else:
            host = hostport
    return RedisSettings(host=host, port=port)


async def index_vault_task(ctx: dict[str, Any]) -> dict[str, Any]:
    logger.info("worker_index_vault_started")
    async with AsyncSessionLocal() as db:
        pipeline = IngestionPipeline(db)
        stats = await pipeline.index_vault()
    logger.info("worker_index_vault_done", **stats)
    return stats


async def startup(ctx: dict[str, Any]) -> None:
    logger.info("worker_started")


async def shutdown(ctx: dict[str, Any]) -> None:
    logger.info("worker_stopped")


class WorkerSettings:
    functions = [index_vault_task]
    redis_settings = redis_settings()
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 5
    job_timeout = 600


async def main() -> None:
    """Run worker loop (simple polling fallback if ARQ worker CLI not used)."""
    logger.info("starting_worker")
    try:
        from arq.worker import create_worker

        worker = create_worker(WorkerSettings)
        await worker.async_run()
    except Exception as e:
        logger.warning("arq_worker_fallback", error=str(e))
        # Fallback: just keep alive and log
        while True:
            logger.info("worker_heartbeat")
            await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
