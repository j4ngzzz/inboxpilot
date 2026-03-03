"""Tests for full diagnostic orchestration: task, routes, and WebSocket."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.testclient import TestClient

from app.db.session import get_session
from app.main import app
from app.models.health_score import HealthScore
from app.schemas.diagnostics import DiagnosticReport, Finding
from app.schemas.dns import (
    DkimResult,
    DmarcResult,
    DnsCheckResponse,
    MxHost,
    SpfResult,
)
from app.services.blacklist_checker import DomainBlacklistResult, IpBlacklistResult
from app.workers.tasks import (
    _compute_health_score,
    _run_diagnostic_impl,
)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

DOMAIN_ID = uuid.uuid4()
DOMAIN_NAME = "example.com"


def _make_domain() -> MagicMock:
    d = MagicMock()
    d.id = DOMAIN_ID
    d.domain = DOMAIN_NAME
    d.sending_ips = ["203.0.113.1"]
    d.dkim_selectors = ["google", "selector1"]
    return d


def _make_dns_response() -> DnsCheckResponse:
    return DnsCheckResponse(
        domain=DOMAIN_NAME,
        checked_at=datetime(2026, 3, 1, 12, 0, 0),
        spf=SpfResult(
            record="v=spf1 include:sendgrid.net -all",
            valid=True,
            dns_lookups=4,
            score=80,
        ),
        dkim=DkimResult(
            records={"google": "v=DKIM1; k=rsa; p=..."},
            valid=True,
            selectors_found=["google"],
            score=100,
        ),
        dmarc=DmarcResult(
            record="v=DMARC1; p=quarantine",
            valid=True,
            policy="quarantine",
            pct=100,
            rua="mailto:dmarc@example.com",
            score=90,
        ),
        mx_hosts=[MxHost(preference=10, hostname="mail.example.com", tls=True)],
        has_starttls=True,
        reverse_dns_valid=True,
        dnssec_enabled=False,
        overall_score=85,
    )


def _make_ip_bl_result() -> IpBlacklistResult:
    return IpBlacklistResult(
        ip_address="203.0.113.1",
        blacklisted=False,
        total_lists_checked=6,
        listed_count=0,
        listings=[],
        failed_providers=[],
        clean=True,
    )


def _make_domain_bl_result() -> DomainBlacklistResult:
    return DomainBlacklistResult(
        domain=DOMAIN_NAME,
        blacklisted=False,
        total_lists_checked=2,
        listed_count=0,
        listings=[],
        failed_providers=[],
        clean=True,
    )


def _make_report() -> DiagnosticReport:
    return DiagnosticReport(
        overall_health_score=85,
        summary="Domain looks healthy.",
        findings=[],
        priority_actions=["Continue monitoring"],
    )


def _scalars_first(obj: Any) -> MagicMock:
    """Mock execute result where .scalars().first() == obj."""
    mock = MagicMock()
    mock.scalars.return_value.first.return_value = obj
    return mock


@pytest.fixture
async def mock_client() -> AsyncGenerator[tuple[AsyncClient, AsyncMock], None]:
    """AsyncClient backed by a fully mocked session (avoids PostgreSQL ARRAY issue)."""
    session: AsyncMock = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()

    async def _override() -> AsyncGenerator[AsyncSession, None]:
        yield session  # type: ignore[misc]

    app.dependency_overrides[get_session] = _override
    transport = ASGITransport(app=app)  # type: ignore[arg-type]
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac, session
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# 1. _compute_health_score tests
# ---------------------------------------------------------------------------


def test_compute_health_score_no_findings() -> None:
    report = DiagnosticReport(
        overall_health_score=90,
        summary="All good",
        findings=[],
        priority_actions=["Monitor"],
    )
    assert _compute_health_score(report) == 100


def test_compute_health_score_severity_deductions() -> None:
    findings = [
        Finding(
            area="SPF",
            severity="CRITICAL",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
        Finding(
            area="DKIM",
            severity="HIGH",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
        Finding(
            area="DMARC",
            severity="MEDIUM",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
        Finding(
            area="Content",
            severity="LOW",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
    ]
    report = DiagnosticReport(
        overall_health_score=50,
        summary="Issues",
        findings=findings,
        priority_actions=["Fix"],
    )
    # 100 - 30 - 20 - 10 - 5 = 35
    assert _compute_health_score(report) == 35


def test_compute_health_score_clamped_at_zero() -> None:
    findings = [
        Finding(
            area="SPF",
            severity="CRITICAL",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
        Finding(
            area="DKIM",
            severity="CRITICAL",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
        Finding(
            area="DMARC",
            severity="CRITICAL",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
        Finding(
            area="Blacklist",
            severity="CRITICAL",
            finding="f",
            impact="i",
            recommendation="r",
            technical_details="t",
        ),
    ]
    report = DiagnosticReport(
        overall_health_score=0,
        summary="Bad",
        findings=findings,
        priority_actions=["Fix all"],
    )
    # 100 - 4*30 = -20 → clamped to 0
    assert _compute_health_score(report) == 0


# ---------------------------------------------------------------------------
# 2. _run_diagnostic_impl tests (core logic, no Celery machinery)
# ---------------------------------------------------------------------------


@patch("app.workers.tasks.get_worker_session_factory")
@patch("app.workers.tasks.publish_progress")
@patch("app.workers.tasks.get_settings")
@patch("app.workers.tasks.run_async")
@patch("app.workers.tasks.check_domain")
def test_run_diagnostic_impl_basic(
    mock_check_domain: MagicMock,
    mock_run_async: MagicMock,
    mock_get_settings: MagicMock,
    mock_publish: MagicMock,
    mock_session_factory: MagicMock,
) -> None:
    """Basic DNS-only diagnostic flow completes and returns results."""
    mock_get_settings.return_value = MagicMock(REDIS_URL="redis://localhost:6379/0")
    mock_session_factory.return_value = MagicMock()
    mock_check_domain.return_value = _make_dns_response()

    mock_run_async.side_effect = [
        _make_domain(),  # _load_domain
        None,  # _persist_dns_check
        _make_ip_bl_result(),  # check_ip_blacklists
        None,  # _persist_blacklist_check (IP)
        _make_domain_bl_result(),  # check_domain_blacklists
        None,  # _persist_blacklist_check (domain)
        _make_report(),  # analyze_diagnostic
        None,  # _persist_health_score
    ]

    result = _run_diagnostic_impl(
        task_id="test-task-id",
        retries=0,
        domain_id=str(DOMAIN_ID),
    )

    assert result["domain"] == DOMAIN_NAME
    assert result["task_id"] == "test-task-id"
    assert result["health_score"]["overall"] == 100  # no findings → 100
    assert result["report"] is not None


@patch("app.workers.tasks.get_worker_session_factory")
@patch("app.workers.tasks.publish_progress")
@patch("app.workers.tasks.get_settings")
@patch("app.workers.tasks.run_async")
@patch("app.workers.tasks.check_domain")
def test_run_diagnostic_impl_publishes_all_progress_steps(
    mock_check_domain: MagicMock,
    mock_run_async: MagicMock,
    mock_get_settings: MagicMock,
    mock_publish: MagicMock,
    mock_session_factory: MagicMock,
) -> None:
    """Verify progress is published for each step."""
    mock_get_settings.return_value = MagicMock(REDIS_URL="redis://localhost:6379/0")
    mock_session_factory.return_value = MagicMock()
    mock_check_domain.return_value = _make_dns_response()

    mock_run_async.side_effect = [
        _make_domain(),
        None,
        _make_ip_bl_result(),
        None,
        _make_domain_bl_result(),
        None,
        _make_report(),
        None,
    ]

    _run_diagnostic_impl(
        task_id="test-task-id",
        retries=0,
        domain_id=str(DOMAIN_ID),
    )

    # Collect all step names from publish_progress calls
    steps = [call.args[2] for call in mock_publish.call_args_list]
    assert "started" in steps
    assert "dns_check" in steps
    assert "blacklist_check" in steps
    assert "llm_analysis" in steps
    assert "health_score" in steps
    assert "completed" in steps


@patch("app.workers.tasks.get_worker_session_factory")
@patch("app.workers.tasks.publish_progress")
@patch("app.workers.tasks.get_settings")
@patch("app.workers.tasks.run_async")
@patch("app.workers.tasks.check_domain")
def test_run_diagnostic_impl_dns_failure_continues(
    mock_check_domain: MagicMock,
    mock_run_async: MagicMock,
    mock_get_settings: MagicMock,
    mock_publish: MagicMock,
    mock_session_factory: MagicMock,
) -> None:
    """DNS check failure doesn't stop blacklist checks from running."""
    mock_get_settings.return_value = MagicMock(REDIS_URL="redis://localhost:6379/0")
    mock_session_factory.return_value = MagicMock()
    mock_check_domain.side_effect = Exception("DNS timeout")

    # run_async calls (no DNS persist, no LLM since dns_result is None)
    mock_run_async.side_effect = [
        _make_domain(),  # _load_domain
        _make_ip_bl_result(),  # check_ip_blacklists
        None,  # _persist_blacklist_check (IP)
        _make_domain_bl_result(),  # check_domain_blacklists
        None,  # _persist_blacklist_check (domain)
        None,  # _persist_health_score
    ]

    result = _run_diagnostic_impl(
        task_id="test-task-id",
        retries=0,
        domain_id=str(DOMAIN_ID),
    )

    assert result["domain"] == DOMAIN_NAME
    assert result["report"] is None  # LLM skipped since DNS failed

    steps_and_statuses = [(call.args[2], call.args[3]) for call in mock_publish.call_args_list]
    assert ("dns_check", "failed") in steps_and_statuses
    assert ("blacklist_check", "completed") in steps_and_statuses


@patch("app.workers.tasks.get_worker_session_factory")
@patch("app.workers.tasks.publish_progress")
@patch("app.workers.tasks.get_settings")
@patch("app.workers.tasks.run_async")
def test_run_diagnostic_impl_raises_on_domain_not_found(
    mock_run_async: MagicMock,
    mock_get_settings: MagicMock,
    mock_publish: MagicMock,
    mock_session_factory: MagicMock,
) -> None:
    """Domain not found propagates as ValueError for the Celery wrapper to retry."""
    mock_get_settings.return_value = MagicMock(REDIS_URL="redis://localhost:6379/0")
    mock_session_factory.return_value = MagicMock()
    mock_run_async.side_effect = ValueError("Domain not found")

    with pytest.raises(ValueError, match="Domain not found"):
        _run_diagnostic_impl(
            task_id="test-task-id",
            retries=1,
            domain_id=str(uuid.uuid4()),
        )


# ---------------------------------------------------------------------------
# 3. POST /api/diagnostics/{domain} route tests
# ---------------------------------------------------------------------------


@patch("app.api.routes.diagnostics.run_full_diagnostic")
async def test_trigger_diagnostic_success(
    mock_task: MagicMock,
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    """POST trigger returns task_id and websocket_url for a known domain."""
    ac, session = mock_client
    domain = _make_domain()
    session.execute.return_value = _scalars_first(domain)
    mock_task.delay.return_value = MagicMock(id="celery-task-123")

    resp = await ac.post(
        "/api/diagnostics/example.com",
        json={"include_inbox_test": False, "include_spam_check": False},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["task_id"] == "celery-task-123"
    assert body["data"]["status"] == "queued"
    assert "/ws/diagnostic/" in body["meta"]["websocket_url"]
    mock_task.delay.assert_called_once()


async def test_trigger_diagnostic_domain_not_found(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    """POST trigger returns error for unknown domain."""
    ac, session = mock_client
    session.execute.return_value = _scalars_first(None)

    resp = await ac.post(
        "/api/diagnostics/nonexistent.com",
        json={},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is not None
    assert "not found" in body["error"]


# ---------------------------------------------------------------------------
# 4. GET /api/diagnostics/{domain}/latest route tests
# ---------------------------------------------------------------------------


async def test_get_latest_diagnostic_with_score(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    """GET latest returns health score when one exists."""
    ac, session = mock_client
    domain = _make_domain()
    hs = HealthScore(
        domain_id=domain.id,
        overall_score=85,
        spf_score=80,
        dkim_score=100,
        dmarc_score=90,
        blacklist_score=100,
        factors={"findings_count": 1},
    )

    # First execute: domain lookup; second execute: health score lookup
    session.execute.side_effect = [
        _scalars_first(domain),
        _scalars_first(hs),
    ]

    resp = await ac.get("/api/diagnostics/example.com/latest")

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["domain"] == DOMAIN_NAME
    assert body["data"]["health_score"]["overall"] == 85


async def test_get_latest_diagnostic_no_score(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    """GET latest returns null health_score when none exists."""
    ac, session = mock_client
    domain = _make_domain()

    session.execute.side_effect = [
        _scalars_first(domain),
        _scalars_first(None),
    ]

    resp = await ac.get("/api/diagnostics/example.com/latest")

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["health_score"] is None


async def test_get_latest_diagnostic_domain_not_found(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    """GET latest returns error for unknown domain."""
    ac, session = mock_client
    session.execute.return_value = _scalars_first(None)

    resp = await ac.get("/api/diagnostics/unknown.com/latest")

    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is not None
    assert "not found" in body["error"]


# ---------------------------------------------------------------------------
# 5. WebSocket /ws/diagnostic/{task_id} tests
# ---------------------------------------------------------------------------


def test_websocket_streams_progress_and_closes() -> None:
    """WebSocket receives progress messages and closes on 'completed'."""
    messages = [
        None,  # first call returns nothing (subscribe ack skipped)
        {
            "type": "message",
            "data": json.dumps(
                {
                    "task_id": "ws-test-123",
                    "step": "dns_check",
                    "status": "in_progress",
                    "progress": 10,
                }
            ).encode(),
        },
        {
            "type": "message",
            "data": json.dumps(
                {
                    "task_id": "ws-test-123",
                    "step": "completed",
                    "status": "completed",
                    "progress": 100,
                }
            ).encode(),
        },
    ]

    mock_pubsub = MagicMock()
    mock_pubsub.subscribe = AsyncMock()
    mock_pubsub.unsubscribe = AsyncMock()
    mock_pubsub.aclose = AsyncMock()
    mock_pubsub.get_message = AsyncMock(side_effect=messages)

    mock_redis = MagicMock()
    mock_redis.pubsub.return_value = mock_pubsub
    mock_redis.aclose = AsyncMock()

    with patch("app.api.routes.diagnostics.aioredis.Redis.from_url", return_value=mock_redis):
        test_client = TestClient(app)
        with test_client.websocket_connect("/ws/diagnostic/ws-test-123") as ws:
            data1 = ws.receive_text()
            parsed1 = json.loads(data1)
            assert parsed1["step"] == "dns_check"
            assert parsed1["status"] == "in_progress"

            data2 = ws.receive_text()
            parsed2 = json.loads(data2)
            assert parsed2["step"] == "completed"
