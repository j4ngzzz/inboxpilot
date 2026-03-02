"""Tests for app/api/routes/domains.py."""

import uuid
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.main import app
from app.models.dns_check import DnsCheck
from app.models.domain import Domain
from app.schemas.dns import DkimResult, DmarcResult, DnsCheckResponse, MxHost, SpfResult

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_domain(domain_name: str = "example.com") -> Domain:
    return Domain(
        id=uuid.uuid4(),
        domain=domain_name,
        user_id=uuid.uuid4(),
        sending_ips=[],
        dkim_selectors=["google", "selector1"],
        monitoring_enabled=True,
    )


def _make_dns_response(domain: str = "example.com") -> DnsCheckResponse:
    return DnsCheckResponse(
        domain=domain,
        checked_at=datetime.utcnow(),
        spf=SpfResult(
            record="v=spf1 include:_spf.google.com ~all",
            valid=True,
            dns_lookups=1,
            score=70,
        ),
        dkim=DkimResult(
            records={"google": "v=DKIM1; k=rsa; p=abc"},
            valid=True,
            selectors_found=["google"],
            score=100,
        ),
        dmarc=DmarcResult(
            record="v=DMARC1; p=reject;",
            valid=True,
            policy="reject",
            score=100,
        ),
        mx_hosts=[MxHost(preference=10, hostname="mail.example.com", tls=True)],
        has_starttls=True,
        reverse_dns_valid=True,
        dnssec_enabled=False,
        overall_score=90,
    )


def _scalars_first(obj: Any) -> MagicMock:
    """Mock execute result where .scalars().first() == obj."""
    mock = MagicMock()
    mock.scalars.return_value.first.return_value = obj
    return mock


def _scalars_all(objs: list[Any]) -> MagicMock:
    """Mock execute result where .scalars().all() == objs."""
    mock = MagicMock()
    mock.scalars.return_value.all.return_value = objs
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
# POST /api/domains
# ---------------------------------------------------------------------------


async def test_add_domain_success(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    session.execute.return_value = _scalars_first(None)  # no duplicate

    resp = await ac.post(
        "/api/domains",
        json={
            "domain": "Example.COM",  # normalized to lowercase
            "user_id": str(uuid.uuid4()),
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is None
    data = body["data"]
    assert data["domain"] == "example.com"
    assert "id" in data
    assert "created_at" in data
    session.add.assert_called_once()
    session.commit.assert_awaited_once()


async def test_add_domain_duplicate(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    session.execute.return_value = _scalars_first(_make_domain())  # already exists

    resp = await ac.post(
        "/api/domains",
        json={"domain": "example.com", "user_id": str(uuid.uuid4())},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] is None
    assert "already exists" in body["error"]
    session.add.assert_not_called()


async def test_add_domain_missing_required_field(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, _ = mock_client
    resp = await ac.post("/api/domains", json={"domain": "example.com"})
    assert resp.status_code == 422  # user_id is required


# ---------------------------------------------------------------------------
# GET /api/domains/{domain}/health
# ---------------------------------------------------------------------------


@patch("app.api.routes.domains.check_domain")
async def test_get_health_success(
    mock_check: MagicMock,
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    domain = _make_domain()
    session.execute.return_value = _scalars_first(domain)
    mock_check.return_value = _make_dns_response()

    resp = await ac.get("/api/domains/example.com/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is None
    data = body["data"]
    assert data["domain"] == "example.com"
    assert data["overall_score"] == 90
    assert data["spf"]["valid"] is True
    assert data["dmarc"]["policy"] == "reject"
    session.add.assert_called_once()
    session.commit.assert_awaited_once()


@patch("app.api.routes.domains.check_domain")
async def test_get_health_normalizes_domain(
    mock_check: MagicMock,
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    domain = _make_domain()
    session.execute.return_value = _scalars_first(domain)
    mock_check.return_value = _make_dns_response()

    resp = await ac.get("/api/domains/EXAMPLE.COM/health")

    assert resp.status_code == 200
    assert resp.json()["error"] is None
    # check_domain should have been called with the normalized lowercase name
    called_req = mock_check.call_args[0][0]
    assert called_req.domain == "example.com"


@patch("app.api.routes.domains.check_domain")
async def test_get_health_not_found(
    mock_check: MagicMock,
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    session.execute.return_value = _scalars_first(None)

    resp = await ac.get("/api/domains/unknown.com/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] is None
    assert "not found" in body["error"]
    mock_check.assert_not_called()


@patch("app.api.routes.domains.check_domain")
async def test_get_health_dns_error(
    mock_check: MagicMock,
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    domain = _make_domain()
    session.execute.return_value = _scalars_first(domain)
    mock_check.side_effect = RuntimeError("DNS timeout")

    resp = await ac.get("/api/domains/example.com/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] is None
    assert "DNS timeout" in body["error"]
    session.add.assert_not_called()


# ---------------------------------------------------------------------------
# GET /api/domains/{domain}/health/history
# ---------------------------------------------------------------------------


async def test_get_history_success(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    domain = _make_domain()
    check1 = DnsCheck(
        id=uuid.uuid4(),
        domain_id=domain.id,
        checked_at=datetime(2026, 3, 1, 12, 0),
        spf_valid=True,
        dkim_valid=True,
        dmarc_valid=True,
        dmarc_policy="reject",
        has_starttls=True,
        reverse_dns_valid=True,
        dnssec_enabled=False,
    )
    check2 = DnsCheck(
        id=uuid.uuid4(),
        domain_id=domain.id,
        checked_at=datetime(2026, 2, 28, 12, 0),
        spf_valid=False,
        dkim_valid=True,
        dmarc_valid=False,
        dmarc_policy=None,
        has_starttls=False,
        reverse_dns_valid=False,
        dnssec_enabled=False,
    )
    session.execute.side_effect = [
        _scalars_first(domain),
        _scalars_all([check1, check2]),
    ]

    resp = await ac.get("/api/domains/example.com/health/history")

    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is None
    items = body["data"]
    assert len(items) == 2
    assert items[0]["spf_valid"] is True
    assert items[0]["dmarc_policy"] == "reject"
    assert items[1]["spf_valid"] is False
    assert items[1]["dmarc_policy"] is None


async def test_get_history_empty(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    domain = _make_domain()
    session.execute.side_effect = [
        _scalars_first(domain),
        _scalars_all([]),
    ]

    resp = await ac.get("/api/domains/example.com/health/history")

    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is None
    assert body["data"] == []


async def test_get_history_not_found(
    mock_client: tuple[AsyncClient, AsyncMock],
) -> None:
    ac, session = mock_client
    session.execute.return_value = _scalars_first(None)

    resp = await ac.get("/api/domains/unknown.com/health/history")

    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] is None
    assert "not found" in body["error"]
