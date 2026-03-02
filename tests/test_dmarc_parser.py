"""Tests for app/services/dmarc_parser.py and app/api/routes/dmarc_reports.py."""

import gzip
import io
import uuid
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.dmarc import DmarcReport, DmarcReportRecord
from app.services.dmarc_parser import (
    _extract_records,
    _to_datetime,
    ingest_report,
    parse_dmarc_bytes,
)

# ---------------------------------------------------------------------------
# Shared fixture data
# ---------------------------------------------------------------------------

FIXTURE_XML_PATH = Path(__file__).parent / "fixtures" / "sample_dmarc_report.xml"

# Canonical parsed-report dict returned by a mocked parsedmarc
MOCK_REPORT: dict[str, Any] = {
    "report_metadata": {
        "org_name": "Google Inc.",
        "email": "noreply-dmarc-support@google.com",
        "report_id": "20240101_example_com",
        "begin_date": datetime(2024, 1, 1, 0, 0, 0),
        "end_date": datetime(2024, 1, 2, 0, 0, 0),
    },
    "policy_published": {
        "domain": "example.com",
        "adkim": "r",
        "aspf": "r",
        "p": "reject",
        "sp": "none",
        "pct": 100,
    },
    "records": [
        {
            "source": {
                "ip_address": "203.0.113.1",
                "country": "US",
                "reverse_dns": "mail.example.com",
                "base_domain": "example.com",
            },
            "count": 150,
            "alignment": {"spf": True, "dkim": True, "dmarc": True},
            "policy_evaluated": {
                "disposition": "none",
                "dkim": "pass",
                "spf": "pass",
                "policy_override_reasons": [],
            },
            "identifiers": {
                "header_from": "example.com",
                "envelope_from": "example.com",
            },
            "auth_results": {
                "dkim": [{"domain": "example.com", "selector": "google", "result": "pass"}],
                "spf": [{"domain": "example.com", "scope": "mfrom", "result": "pass"}],
            },
        },
        {
            "source": {
                "ip_address": "198.51.100.5",
                "country": None,
                "reverse_dns": None,
                "base_domain": None,
            },
            "count": 20,
            "alignment": {"spf": False, "dkim": False, "dmarc": False},
            "policy_evaluated": {
                "disposition": "reject",
                "dkim": "fail",
                "spf": "fail",
                "policy_override_reasons": [],
            },
            "identifiers": {
                "header_from": "example.com",
                "envelope_from": None,
            },
            "auth_results": {
                "dkim": [{"domain": "example.com", "selector": "google", "result": "fail"}],
                "spf": [{"domain": "example.com", "scope": "mfrom", "result": "fail"}],
            },
        },
    ],
}


# ---------------------------------------------------------------------------
# Unit: _to_datetime
# ---------------------------------------------------------------------------


def test_to_datetime_with_datetime_object() -> None:
    dt = datetime(2024, 1, 1, 12, 0, 0)
    assert _to_datetime(dt) == dt


def test_to_datetime_with_epoch_int() -> None:
    result = _to_datetime(1704067200)
    assert result == datetime(2024, 1, 1, 0, 0, 0)


def test_to_datetime_with_iso_string() -> None:
    result = _to_datetime("2024-01-01T00:00:00")
    assert result == datetime(2024, 1, 1, 0, 0, 0)


def test_to_datetime_with_none_returns_utcnow() -> None:
    before = datetime.utcnow()
    result = _to_datetime(None)
    after = datetime.utcnow()
    assert before <= result <= after


# ---------------------------------------------------------------------------
# Unit: _extract_records
# ---------------------------------------------------------------------------


def test_extract_records_count_and_fields() -> None:
    records = _extract_records(MOCK_REPORT)
    assert len(records) == 2


def test_extract_records_passing_record() -> None:
    records = _extract_records(MOCK_REPORT)
    passing = records[0]
    assert passing["source_ip"] == "203.0.113.1"
    assert passing["count"] == 150
    assert passing["dkim_aligned"] is True
    assert passing["spf_aligned"] is True
    assert passing["dkim_result"] == "pass"
    assert passing["spf_result"] == "pass"
    assert passing["header_from"] == "example.com"
    assert passing["envelope_from"] == "example.com"
    assert passing["reverse_dns"] == "mail.example.com"
    assert passing["country"] == "US"


def test_extract_records_failing_record() -> None:
    records = _extract_records(MOCK_REPORT)
    failing = records[1]
    assert failing["source_ip"] == "198.51.100.5"
    assert failing["count"] == 20
    assert failing["dkim_aligned"] is False
    assert failing["spf_aligned"] is False
    assert failing["disposition"] == "reject"
    assert failing["envelope_from"] is None
    assert failing["reverse_dns"] is None
    assert failing["country"] is None


def test_extract_records_empty_report() -> None:
    assert _extract_records({}) == []
    assert _extract_records({"records": []}) == []


def test_extract_records_missing_auth_results() -> None:
    """Gracefully handle records with no auth_results."""
    minimal_report = {
        "records": [
            {
                "source": {"ip_address": "1.2.3.4"},
                "count": 5,
                "alignment": {"spf": False, "dkim": False},
                "policy_evaluated": {"disposition": "none"},
                "identifiers": {"header_from": "example.com"},
                # no auth_results key
            }
        ]
    }
    records = _extract_records(minimal_report)
    assert len(records) == 1
    assert records[0]["dkim_result"] == "none"
    assert records[0]["spf_result"] == "none"


# ---------------------------------------------------------------------------
# Unit: parse_dmarc_bytes — file format handling
# ---------------------------------------------------------------------------


@patch("parsedmarc.parse_aggregate_report_xml")
def test_parse_dmarc_bytes_xml(mock_parse: MagicMock) -> None:
    mock_parse.return_value = MOCK_REPORT
    xml_bytes = b"<feedback><report_metadata></report_metadata></feedback>"
    result = parse_dmarc_bytes(xml_bytes, "report.xml")
    mock_parse.assert_called_once_with(xml_bytes.decode("utf-8"), offline=True)
    assert result is MOCK_REPORT


@patch("parsedmarc.parse_aggregate_report_xml")
def test_parse_dmarc_bytes_gz(mock_parse: MagicMock) -> None:
    mock_parse.return_value = MOCK_REPORT
    xml_str = "<feedback></feedback>"
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
        gz.write(xml_str.encode("utf-8"))
    gz_bytes = buf.getvalue()

    result = parse_dmarc_bytes(gz_bytes, "report.xml.gz")
    mock_parse.assert_called_once_with(xml_str, offline=True)
    assert result is MOCK_REPORT


@patch("parsedmarc.parse_aggregate_report_xml")
def test_parse_dmarc_bytes_zip(mock_parse: MagicMock) -> None:
    mock_parse.return_value = MOCK_REPORT
    xml_str = "<feedback></feedback>"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("report.xml", xml_str)
    zip_bytes = buf.getvalue()

    result = parse_dmarc_bytes(zip_bytes, "report.zip")
    mock_parse.assert_called_once_with(xml_str, offline=True)
    assert result is MOCK_REPORT


def test_parse_dmarc_bytes_unsupported_extension() -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        parse_dmarc_bytes(b"data", "report.csv")


def test_parse_dmarc_bytes_zip_no_xml() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w") as zf:
        zf.writestr("readme.txt", "no xml here")
    with pytest.raises(ValueError, match="No .xml file"):
        parse_dmarc_bytes(buf.getvalue(), "report.zip")


# ---------------------------------------------------------------------------
# Integration: ingest_report (uses real in-memory SQLite DB)
# ---------------------------------------------------------------------------


@patch("parsedmarc.parse_aggregate_report_xml")
async def test_ingest_report_creates_db_rows(
    mock_parse: MagicMock,
    async_session: AsyncSession,
) -> None:
    mock_parse.return_value = MOCK_REPORT
    domain_id = uuid.uuid4()

    result = await ingest_report(b"<xml/>", "report.xml", domain_id, async_session)

    assert result["org_name"] == "Google Inc."
    assert result["domain"] == "example.com"
    assert result["total_messages"] == 170  # 150 + 20
    assert result["pass_count"] == 150
    assert result["fail_count"] == 20
    assert result["record_count"] == 2

    # Verify DB rows were written
    stmt = select(DmarcReport).where(DmarcReport.domain_id == domain_id)
    db_report = (await async_session.execute(stmt)).scalars().first()
    assert db_report is not None
    assert db_report.report_id == "20240101_example_com"

    rec_stmt = select(DmarcReportRecord).where(DmarcReportRecord.report_id == db_report.id)
    db_records = (await async_session.execute(rec_stmt)).scalars().all()
    assert len(db_records) == 2


@patch("parsedmarc.parse_aggregate_report_xml")
async def test_ingest_report_pass_counts(
    mock_parse: MagicMock,
    async_session: AsyncSession,
) -> None:
    """pass_count = sum of counts where dkim_aligned OR spf_aligned."""
    mock_parse.return_value = MOCK_REPORT
    domain_id = uuid.uuid4()

    result = await ingest_report(b"<xml/>", "report.xml", domain_id, async_session)

    assert result["pass_count"] == 150
    assert result["fail_count"] == 20


# ---------------------------------------------------------------------------
# API: GET /api/dmarc-reports/{domain_id}/summary
# ---------------------------------------------------------------------------


async def test_summary_no_reports(client: AsyncClient) -> None:
    domain_id = uuid.uuid4()
    resp = await client.get(f"/api/dmarc-reports/{domain_id}/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is None
    data = body["data"]
    assert data["total_reports"] == 0
    assert data["total_messages"] == 0
    assert data["pass_rate"] == 0.0


async def test_summary_with_reports(
    client: AsyncClient,
    async_session: AsyncSession,
) -> None:
    domain_id = uuid.uuid4()
    now = datetime.utcnow()

    report1 = DmarcReport(
        domain_id=domain_id,
        report_id="rep1",
        org_name="Google",
        begin_date=now - timedelta(days=5),
        end_date=now - timedelta(days=4),
        policy_domain="example.com",
        policy_published="reject",
        total_messages=100,
        pass_count=90,
        fail_count=10,
    )
    report2 = DmarcReport(
        domain_id=domain_id,
        report_id="rep2",
        org_name="Google",
        begin_date=now - timedelta(days=2),
        end_date=now - timedelta(days=1),
        policy_domain="example.com",
        policy_published="reject",
        total_messages=200,
        pass_count=180,
        fail_count=20,
    )
    async_session.add(report1)
    async_session.add(report2)
    await async_session.commit()

    resp = await client.get(f"/api/dmarc-reports/{domain_id}/summary?days=30")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total_reports"] == 2
    assert data["total_messages"] == 300
    assert data["pass_count"] == 270
    assert data["fail_count"] == 30
    assert data["pass_rate"] == 90.0


async def test_summary_excludes_old_reports(
    client: AsyncClient,
    async_session: AsyncSession,
) -> None:
    domain_id = uuid.uuid4()
    now = datetime.utcnow()

    old_report = DmarcReport(
        domain_id=domain_id,
        report_id="old_rep",
        org_name="Google",
        begin_date=now - timedelta(days=60),
        end_date=now - timedelta(days=59),
        policy_domain="example.com",
        policy_published="reject",
        total_messages=500,
        pass_count=400,
        fail_count=100,
    )
    async_session.add(old_report)
    await async_session.commit()

    resp = await client.get(f"/api/dmarc-reports/{domain_id}/summary?days=30")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total_reports"] == 0  # outside 30-day window
    assert data["total_messages"] == 0


# ---------------------------------------------------------------------------
# API: POST /api/dmarc-reports/upload
# ---------------------------------------------------------------------------


@patch("app.services.dmarc_parser.parsedmarc.parse_aggregate_report_xml")
async def test_upload_xml(mock_parse: MagicMock, client: AsyncClient) -> None:
    mock_parse.return_value = MOCK_REPORT
    domain_id = uuid.uuid4()
    xml_bytes = b"<feedback></feedback>"

    resp = await client.post(
        f"/api/dmarc-reports/upload?domain_id={domain_id}",
        files={"file": ("report.xml", xml_bytes, "application/xml")},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["error"] is None
    data = body["data"]
    assert data["total_messages"] == 170
    assert data["pass_count"] == 150
    assert data["fail_count"] == 20
    assert data["record_count"] == 2
    assert data["org_name"] == "Google Inc."


@patch("app.services.dmarc_parser.parsedmarc.parse_aggregate_report_xml")
async def test_upload_gz(mock_parse: MagicMock, client: AsyncClient) -> None:
    mock_parse.return_value = MOCK_REPORT
    domain_id = uuid.uuid4()

    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
        gz.write(b"<feedback></feedback>")
    gz_bytes = buf.getvalue()

    resp = await client.post(
        f"/api/dmarc-reports/upload?domain_id={domain_id}",
        files={"file": ("report.xml.gz", gz_bytes, "application/gzip")},
    )

    assert resp.status_code == 200
    assert resp.json()["error"] is None


@patch("app.services.dmarc_parser.parsedmarc.parse_aggregate_report_xml")
async def test_upload_zip(mock_parse: MagicMock, client: AsyncClient) -> None:
    mock_parse.return_value = MOCK_REPORT
    domain_id = uuid.uuid4()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w") as zf:
        zf.writestr("report.xml", "<feedback></feedback>")
    zip_bytes = buf.getvalue()

    resp = await client.post(
        f"/api/dmarc-reports/upload?domain_id={domain_id}",
        files={"file": ("report.zip", zip_bytes, "application/zip")},
    )

    assert resp.status_code == 200
    assert resp.json()["error"] is None


async def test_upload_unsupported_extension(client: AsyncClient) -> None:
    domain_id = uuid.uuid4()
    resp = await client.post(
        f"/api/dmarc-reports/upload?domain_id={domain_id}",
        files={"file": ("report.csv", b"data", "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] is None
    assert "Unsupported" in body["error"]


async def test_upload_missing_domain_id(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/dmarc-reports/upload",
        files={"file": ("report.xml", b"<xml/>", "application/xml")},
    )
    # FastAPI returns 422 when a required query param is missing
    assert resp.status_code == 422
