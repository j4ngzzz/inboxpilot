"""Worker helper utilities for Celery tasks.

Provides bridging between async services and sync Celery workers,
worker-safe DB session creation, and Redis progress publishing.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, TypeVar

import redis
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

T = TypeVar("T")


def run_async(coro: Any) -> Any:
    """Run an async coroutine from a synchronous Celery task.

    Safe with the prefork pool: each forked worker process has no running
    event loop, so ``asyncio.run()`` creates a fresh one per call.
    """
    return asyncio.run(coro)


def get_worker_session_factory() -> async_sessionmaker[AsyncSession]:
    """Create a fresh async session factory for use inside a Celery worker.

    NOT cached — Celery's prefork pool forks processes, and shared engines
    would corrupt connection pools across fork boundaries. Each task
    invocation gets its own engine with a small pool.
    """
    settings = get_settings()
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=3,
    )
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


def publish_progress(
    redis_url: str,
    task_id: str,
    step: str,
    status: str,
    progress: int,
    detail: str | None = None,
    error: str | None = None,
) -> None:
    """Publish a progress message to Redis pubsub channel ``diagnostic:{task_id}``.

    Opens a sync Redis connection, publishes one JSON message, then closes.
    Called ~7 times per diagnostic run so the overhead is negligible.
    """
    channel = f"diagnostic:{task_id}"
    message: dict[str, Any] = {
        "task_id": task_id,
        "step": step,
        "status": status,
        "progress": progress,
    }
    if detail is not None:
        message["detail"] = detail
    if error is not None:
        message["error"] = error

    client = redis.Redis.from_url(redis_url)
    try:
        client.publish(channel, json.dumps(message))
    finally:
        client.close()
