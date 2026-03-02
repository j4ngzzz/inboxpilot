"""Tests for app/services/llm_analyzer.py."""

from __future__ import annotations

import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import anthropic
import httpx

from app.schemas.diagnostics import DiagnosticReport
from app.schemas.dns import DkimResult, DmarcResult, DnsCheckResponse, MxHost, SpfResult
from app.schemas.inbox_placement import InboxTestResponse, SeedResult
from app.services.blacklist_checker import (
    DomainBlacklistResult,
    IpBlacklistResult,
)
from app.services.dmarc_parser import IngestResult
from app.services.llm_analyzer import (
    _build_fallback_report,
    analyze_diagnostic,
    assemble_diagnostic_payload,
)
from app.services.spam_scorer import SpamResult, SpamRule

# ---------------------------------------------------------------------------
# Shared fixtures / helpers
# ---------------------------------------------------------------------------

VALID_REPORT_JSON = json.dumps(
    {
        "overall_health_score": 72,
        "summary": "Your domain has some issues to address.",
        "findings": [
            {
                "area": "DMARC",
                "severity": "HIGH",
                "finding": "DMARC policy is none",
                "impact": "No enforcement",
                "recommendation": "Set p=quarantine",
                "technical_details": "v=DMARC1; p=none",
            }
        ],
        "priority_actions": ["Set p=quarantine", "Enable DKIM", "Fix SPF"],
    }
)


class _MockTextBlock:
    def __init__(self, text: str) -> None:
        self.text = text


class _MockResponse:
    def __init__(self, text: str) -> None:
        self.content = [_MockTextBlock(text)]


def _make_dns_response(
    spf_valid: bool = True,
    spf_record: str | None = "v=spf1 include:sendgrid.net ~all",
    dkim_valid: bool = True,
    dkim_selectors: list[str] | None = None,
    dmarc_valid: bool = True,
    dmarc_record: str | None = "v=DMARC1; p=quarantine",
    dmarc_policy: str | None = "quarantine",
) -> DnsCheckResponse:
    return DnsCheckResponse(
        domain="example.com",
        checked_at=datetime(2026, 3, 1, 12, 0, 0),
        spf=SpfResult(
            record=spf_record,
            valid=spf_valid,
            dns_lookups=4,
            warnings=[],
            score=80,
        ),
        dkim=DkimResult(
            records={"google": "v=DKIM1; k=rsa; p=..."},
            valid=dkim_valid,
            selectors_found=dkim_selectors if dkim_selectors is not None else ["google"],
            score=100,
        ),
        dmarc=DmarcResult(
            record=dmarc_record,
            valid=dmarc_valid,
            policy=dmarc_policy,
            subdomain_policy=None,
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


# ---------------------------------------------------------------------------
# 1. test_assemble_diagnostic_payload
# ---------------------------------------------------------------------------


def test_assemble_diagnostic_payload() -> None:
    """assemble_diagnostic_payload maps all service outputs to the LLM schema."""
    dns = _make_dns_response()

    ip_result = IpBlacklistResult(
        ip_address="203.0.113.1",
        blacklisted=False,
        total_lists_checked=6,
        listed_count=0,
        listings=[],
        failed_providers=[],
        clean=True,
    )
    domain_result = DomainBlacklistResult(
        domain="example.com",
        blacklisted=False,
        total_lists_checked=2,
        listed_count=0,
        listings=[],
        failed_providers=[],
        clean=True,
    )
    spam: SpamResult = SpamResult(
        score=1.5,
        threshold=5.0,
        is_spam=False,
        rules=[SpamRule(score=0.9, rule="SPF_SOFTFAIL", description="SPF soft fail")],
    )
    inbox = InboxTestResponse(
        test_id="abc123",
        status="completed",
        total_seeds=4,
        inbox_count=3,
        spam_count=1,
        missing_count=0,
        inbox_rate=75.0,
        spam_rate=25.0,
        results=[
            SeedResult(
                seed_email="seed@gmail.com",
                provider="gmail",
                placement="inbox",
                folder="INBOX",
                latency_seconds=2.1,
            )
        ],
    )
    dmarc: IngestResult = IngestResult(
        report_id="rpt-1",
        org_name="Google",
        domain="example.com",
        total_messages=10000,
        pass_count=9500,
        fail_count=500,
        record_count=12,
    )

    payload = assemble_diagnostic_payload(
        domain="example.com",
        sending_ips=["203.0.113.1"],
        dns=dns,
        blacklist_ip=ip_result,
        blacklist_domain=domain_result,
        spam=spam,
        inbox=inbox,
        dmarc=dmarc,
    )

    # Top-level keys
    assert payload["domain"] == "example.com"
    assert "checked_at" in payload

    # Authentication section
    auth = payload["authentication"]
    assert auth["spf"]["status"] == "pass"
    assert auth["spf"]["record"] == "v=spf1 include:sendgrid.net ~all"
    assert auth["dkim"]["status"] == "pass"
    assert auth["dkim"]["selectors_found"] == ["google"]
    assert auth["dmarc"]["status"] == "pass"
    assert auth["dmarc"]["policy"] == "quarantine"
    assert auth["dmarc"]["rua_configured"] is True

    # Infrastructure section
    infra = payload["infrastructure"]
    assert infra["sending_ips"] == ["203.0.113.1"]
    assert infra["has_starttls"] is True
    assert infra["reverse_dns"] == "pass"
    assert len(infra["mx_records"]) == 1
    assert infra["mx_records"][0]["host"] == "mail.example.com"

    # Blacklists section
    bl = payload["blacklists"]
    assert bl["total_checked"] == 8
    assert bl["listed_on"] == []
    assert bl["clean_count"] == 8

    # Spam section
    sa = payload["spam_analysis"]
    assert sa["spamassassin_score"] == 1.5
    assert sa["is_spam"] is False
    assert len(sa["top_rules"]) == 1

    # Inbox placement section
    ip_sec = payload["inbox_placement"]
    assert ip_sec["inbox_rate"] == 75.0
    assert "gmail" in ip_sec["by_provider"]

    # DMARC summary section
    dm = payload["dmarc_report_summary"]
    assert dm["total_messages"] == 10000
    assert dm["pass_rate"] == 95.0


def test_assemble_diagnostic_payload_omits_none_sections() -> None:
    """Optional sections are omitted when inputs are None."""
    dns = _make_dns_response()
    payload = assemble_diagnostic_payload(
        domain="example.com",
        sending_ips=[],
        dns=dns,
    )
    assert "blacklists" not in payload
    assert "spam_analysis" not in payload
    assert "inbox_placement" not in payload
    assert "dmarc_report_summary" not in payload


def test_assemble_diagnostic_payload_missing_spf() -> None:
    """SPF status is 'missing' when record is None."""
    dns = _make_dns_response(spf_record=None, spf_valid=False)
    payload = assemble_diagnostic_payload(domain="example.com", sending_ips=[], dns=dns)
    assert payload["authentication"]["spf"]["status"] == "missing"


def test_assemble_diagnostic_payload_fail_spf() -> None:
    """SPF status is 'fail' when record exists but valid=False."""
    dns = _make_dns_response(spf_record="v=spf1 -all", spf_valid=False)
    payload = assemble_diagnostic_payload(domain="example.com", sending_ips=[], dns=dns)
    assert payload["authentication"]["spf"]["status"] == "fail"


# ---------------------------------------------------------------------------
# 2. test_analyze_diagnostic_valid
# ---------------------------------------------------------------------------


async def test_analyze_diagnostic_valid() -> None:
    """analyze_diagnostic returns a DiagnosticReport when Claude returns valid JSON."""
    dns = _make_dns_response()
    payload = assemble_diagnostic_payload(domain="example.com", sending_ips=[], dns=dns)

    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(return_value=_MockResponse(VALID_REPORT_JSON))

    with patch("app.services.llm_analyzer.anthropic.AsyncAnthropic", return_value=mock_client):
        result = await analyze_diagnostic(payload)

    assert isinstance(result, DiagnosticReport)
    assert result.overall_health_score == 72
    assert len(result.findings) == 1
    assert result.findings[0].area == "DMARC"
    assert len(result.priority_actions) == 3
    mock_client.messages.create.assert_awaited_once()


async def test_analyze_diagnostic_strips_markdown_fencing() -> None:
    """Markdown fences around JSON are stripped before parsing."""
    fenced = f"```json\n{VALID_REPORT_JSON}\n```"
    dns = _make_dns_response()
    payload = assemble_diagnostic_payload(domain="example.com", sending_ips=[], dns=dns)

    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(return_value=_MockResponse(fenced))

    with patch("app.services.llm_analyzer.anthropic.AsyncAnthropic", return_value=mock_client):
        result = await analyze_diagnostic(payload)

    assert isinstance(result, DiagnosticReport)
    assert result.overall_health_score == 72


# ---------------------------------------------------------------------------
# 3. test_analyze_diagnostic_retry
# ---------------------------------------------------------------------------


async def test_analyze_diagnostic_retry() -> None:
    """analyze_diagnostic retries once when first response is malformed JSON."""
    dns = _make_dns_response()
    payload = assemble_diagnostic_payload(domain="example.com", sending_ips=[], dns=dns)

    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(
        side_effect=[
            _MockResponse("not valid json at all {{{"),
            _MockResponse(VALID_REPORT_JSON),
        ]
    )

    with patch("app.services.llm_analyzer.anthropic.AsyncAnthropic", return_value=mock_client):
        result = await analyze_diagnostic(payload)

    assert isinstance(result, DiagnosticReport)
    assert mock_client.messages.create.await_count == 2


async def test_analyze_diagnostic_retry_with_schema_mismatch() -> None:
    """Retry fires on ValidationError (valid JSON but wrong schema)."""
    dns = _make_dns_response()
    payload = assemble_diagnostic_payload(domain="example.com", sending_ips=[], dns=dns)

    bad_json = json.dumps({"wrong_field": "oops"})

    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(
        side_effect=[
            _MockResponse(bad_json),
            _MockResponse(VALID_REPORT_JSON),
        ]
    )

    with patch("app.services.llm_analyzer.anthropic.AsyncAnthropic", return_value=mock_client):
        result = await analyze_diagnostic(payload)

    assert isinstance(result, DiagnosticReport)
    assert mock_client.messages.create.await_count == 2


# ---------------------------------------------------------------------------
# 4. test_analyze_diagnostic_fallback
# ---------------------------------------------------------------------------


async def test_analyze_diagnostic_fallback() -> None:
    """analyze_diagnostic returns a fallback report when the API raises APIError."""
    dns = _make_dns_response(spf_valid=False, spf_record=None)  # missing SPF
    payload = assemble_diagnostic_payload(domain="example.com", sending_ips=[], dns=dns)

    mock_request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    api_error = anthropic.APIConnectionError(request=mock_request)

    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(side_effect=api_error)

    with patch("app.services.llm_analyzer.anthropic.AsyncAnthropic", return_value=mock_client):
        result = await analyze_diagnostic(payload)

    assert isinstance(result, DiagnosticReport)
    # Fallback must produce a valid, bounded score
    assert 0 <= result.overall_health_score <= 100
    assert len(result.priority_actions) >= 1


# ---------------------------------------------------------------------------
# 5. test_build_fallback_report
# ---------------------------------------------------------------------------


def test_build_fallback_report_all_bad_signals() -> None:
    """_build_fallback_report produces correct findings for every bad signal."""
    payload: dict = {
        "authentication": {
            "spf": {"status": "fail", "record": "v=spf1 -all"},
            "dkim": {"status": "missing", "selectors_found": []},
            "dmarc": {"status": "pass", "policy": "none", "record": "v=DMARC1; p=none"},
        },
        "blacklists": {
            "total_checked": 6,
            "listed_on": [
                {"list": "zen.spamhaus.org", "categories": ["spam"]},
                {"list": "b.barracudacentral.org", "categories": ["spam"]},
                {"list": "bl.spamcop.net", "categories": ["spam"]},
            ],
        },
        "spam_analysis": {
            "spamassassin_score": 6.2,
            "threshold": 5.0,
            "is_spam": True,
        },
    }

    report = _build_fallback_report(payload)

    areas = {f.area for f in report.findings}
    severities = {f.severity for f in report.findings}

    assert "SPF" in areas
    assert "DKIM" in areas
    assert "DMARC" in areas
    assert "Blacklist" in areas
    assert "Content" in areas
    assert "CRITICAL" in severities
    assert "HIGH" in severities
    assert 0 <= report.overall_health_score <= 100
    assert len(report.priority_actions) == 3


def test_build_fallback_report_clean_domain() -> None:
    """_build_fallback_report gives near-perfect score for a healthy domain."""
    payload: dict = {
        "authentication": {
            "spf": {"status": "pass", "record": "v=spf1 include:sendgrid.net -all"},
            "dkim": {"status": "pass", "selectors_found": ["google"]},
            "dmarc": {"status": "pass", "policy": "reject", "record": "v=DMARC1; p=reject"},
        },
        "blacklists": {"total_checked": 6, "listed_on": [], "clean_count": 6},
        "spam_analysis": {"spamassassin_score": 0.5, "threshold": 5.0, "is_spam": False},
    }

    report = _build_fallback_report(payload)

    assert report.overall_health_score == 100
    assert report.findings == []
    assert len(report.priority_actions) == 1  # generic "keep monitoring" message


def test_build_fallback_report_score_deductions() -> None:
    """Score deductions are applied correctly for SPF fail + DMARC none."""
    payload: dict = {
        "authentication": {
            "spf": {"status": "fail", "record": "v=spf1 ~all"},
            "dkim": {"status": "pass", "selectors_found": ["s1"]},
            "dmarc": {"status": "pass", "policy": "none", "record": "v=DMARC1; p=none"},
        },
    }

    report = _build_fallback_report(payload)

    # SPF fail = -25, DMARC none = -15 → 60
    assert report.overall_health_score == 60
    spf_finding = next(f for f in report.findings if f.area == "SPF")
    assert spf_finding.severity == "CRITICAL"


def test_build_fallback_report_score_clamped_at_zero() -> None:
    """Score is clamped to 0 even when deductions exceed 100."""
    payload: dict = {
        "authentication": {
            "spf": {"status": "fail", "record": "v=spf1 ~all"},
            "dkim": {"status": "missing"},
            "dmarc": {"status": "missing"},
        },
        "blacklists": {
            "listed_on": [
                {"list": "zen.spamhaus.org"},
                {"list": "b.barracudacentral.org"},
                {"list": "bl.spamcop.net"},
            ]
        },
        "spam_analysis": {"spamassassin_score": 7.5, "threshold": 5.0},
    }

    report = _build_fallback_report(payload)
    assert report.overall_health_score >= 0
