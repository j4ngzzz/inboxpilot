"""Tests for app.workers.helpers — run_async, get_worker_session_factory, publish_progress."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

from app.workers.helpers import (
    get_worker_session_factory,
    publish_progress,
    run_async,
)

# ---------------------------------------------------------------------------
# run_async
# ---------------------------------------------------------------------------


async def _async_add(a: int, b: int) -> int:
    return a + b


async def _async_raise() -> None:
    raise ValueError("boom")


def test_run_async_returns_coroutine_result() -> None:
    result = run_async(_async_add(3, 4))
    assert result == 7


def test_run_async_propagates_exception() -> None:
    try:
        run_async(_async_raise())
        raised = False
    except ValueError as exc:
        raised = True
        assert str(exc) == "boom"
    assert raised, "Expected ValueError to propagate"


# ---------------------------------------------------------------------------
# get_worker_session_factory
# ---------------------------------------------------------------------------


@patch("app.workers.helpers.create_async_engine")
@patch("app.workers.helpers.get_settings")
def test_get_worker_session_factory_creates_engine(
    mock_settings: MagicMock,
    mock_create_engine: MagicMock,
) -> None:
    mock_settings.return_value.DATABASE_URL = "postgresql+asyncpg://localhost/test"
    mock_create_engine.return_value = MagicMock()

    factory = get_worker_session_factory()

    mock_create_engine.assert_called_once()
    call_kwargs: dict[str, Any] = mock_create_engine.call_args[1]
    assert call_kwargs["pool_pre_ping"] is True
    assert call_kwargs["pool_size"] == 2
    assert factory is not None


@patch("app.workers.helpers.create_async_engine")
@patch("app.workers.helpers.get_settings")
def test_get_worker_session_factory_not_cached(
    mock_settings: MagicMock,
    mock_create_engine: MagicMock,
) -> None:
    """Each call creates a new engine (no caching across fork boundaries)."""
    mock_settings.return_value.DATABASE_URL = "postgresql+asyncpg://localhost/test"
    mock_create_engine.return_value = MagicMock()

    get_worker_session_factory()
    get_worker_session_factory()

    assert mock_create_engine.call_count == 2


# ---------------------------------------------------------------------------
# publish_progress
# ---------------------------------------------------------------------------


@patch("app.workers.helpers.redis.Redis")
def test_publish_progress_sends_json(mock_redis_cls: MagicMock) -> None:
    mock_client = MagicMock()
    mock_redis_cls.from_url.return_value = mock_client

    publish_progress(
        redis_url="redis://localhost:6379/0",
        task_id="task-123",
        step="dns_check",
        status="running",
        progress=25,
        detail="Checking SPF",
    )

    mock_redis_cls.from_url.assert_called_once_with("redis://localhost:6379/0")
    published_channel, published_data = mock_client.publish.call_args[0]
    assert published_channel == "diagnostic:task-123"
    payload: dict[str, Any] = json.loads(published_data)
    assert payload["task_id"] == "task-123"
    assert payload["step"] == "dns_check"
    assert payload["status"] == "running"
    assert payload["progress"] == 25
    assert payload["detail"] == "Checking SPF"
    assert "error" not in payload
    mock_client.close.assert_called_once()


@patch("app.workers.helpers.redis.Redis")
def test_publish_progress_includes_error(mock_redis_cls: MagicMock) -> None:
    mock_client = MagicMock()
    mock_redis_cls.from_url.return_value = mock_client

    publish_progress(
        redis_url="redis://localhost:6379/0",
        task_id="task-456",
        step="failed",
        status="error",
        progress=100,
        error="DNS timeout",
    )

    published_data = mock_client.publish.call_args[0][1]
    payload: dict[str, Any] = json.loads(published_data)
    assert payload["error"] == "DNS timeout"
    assert "detail" not in payload


@patch("app.workers.helpers.redis.Redis")
def test_publish_progress_closes_on_error(mock_redis_cls: MagicMock) -> None:
    """Redis client is closed even if publish raises."""
    mock_client = MagicMock()
    mock_client.publish.side_effect = ConnectionError("redis down")
    mock_redis_cls.from_url.return_value = mock_client

    try:
        publish_progress(
            redis_url="redis://localhost:6379/0",
            task_id="task-789",
            step="dns_check",
            status="running",
            progress=10,
        )
    except ConnectionError:
        pass

    mock_client.close.assert_called_once()
