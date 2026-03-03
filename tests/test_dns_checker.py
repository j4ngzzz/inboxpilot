from typing import Any
from unittest.mock import MagicMock, patch

import dns.resolver

from app.schemas.dns import DnsCheckRequest
from app.services.dns_checker import (
    _scan_dkim_selectors,
    check_domain,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_checkdmarc_result(
    spf_record: str | None = "v=spf1 include:_spf.google.com -all",
    spf_valid: bool = True,
    spf_lookups: int = 2,
    spf_warnings: list[str] | None = None,
    dkim_selectors: dict[str, dict[str, str]] | None = None,
    dmarc_record: str | None = "v=DMARC1; p=reject; rua=mailto:dmarc@example.com",
    dmarc_valid: bool = True,
    dmarc_policy: str = "reject",
    mx_hosts: list[dict] | None = None,
    has_starttls: bool = True,
    reverse_dns_valid: bool = True,
    dnssec_valid: bool = False,
) -> dict[str, Any]:
    if spf_warnings is None:
        spf_warnings = []
    if dkim_selectors is None:
        dkim_selectors = {"google": {"record": "v=DKIM1; k=rsa; p=MIGfMA0"}}
    if mx_hosts is None:
        mx_hosts = [{"preference": 10, "hostname": "mail.example.com", "starttls": has_starttls}]

    return {
        "spf": {
            "record": spf_record,
            "valid": spf_valid,
            "dns_lookups": spf_lookups,
            "warnings": spf_warnings,
        },
        "dkim": dkim_selectors,
        "dmarc": {
            "record": dmarc_record,
            "valid": dmarc_valid,
            "tags": {
                "p": {"value": dmarc_policy},
                "pct": {"value": 100},
                "rua": {"value": ["mailto:dmarc@example.com"]},
            },
        },
        "mx": {"hosts": mx_hosts},
        "reverse_dns_valid": reverse_dns_valid,
        "dnssec": {"valid": dnssec_valid},
    }


# ---------------------------------------------------------------------------
# Test 1 — full pass
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_full_pass(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [_make_checkdmarc_result()]

    req = DnsCheckRequest(domain="example.com")
    resp = check_domain(req)

    assert resp.spf.score == 100
    assert resp.dkim.score == 100
    assert resp.dmarc.score == 100
    assert resp.overall_score == 100
    assert resp.has_starttls is True
    assert resp.reverse_dns_valid is True


# ---------------------------------------------------------------------------
# Test 2 — SPF softfail (~all)
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_spf_softfail(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [
        _make_checkdmarc_result(spf_record="v=spf1 include:_spf.google.com ~all")
    ]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.spf.score == 70


# ---------------------------------------------------------------------------
# Test 3 — SPF neutral (?all)
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_spf_neutral(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [
        _make_checkdmarc_result(spf_record="v=spf1 include:_spf.google.com ?all")
    ]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.spf.score == 30


# ---------------------------------------------------------------------------
# Test 4 — missing SPF
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_missing_spf(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [_make_checkdmarc_result(spf_record=None, spf_valid=False)]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.spf.score == 0


# ---------------------------------------------------------------------------
# Test 5 — no DKIM selectors found
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker._scan_dkim_selectors")
@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_no_dkim(mock_cd: MagicMock, mock_scan: MagicMock) -> None:
    mock_cd.check_domains.return_value = [_make_checkdmarc_result(dkim_selectors={})]
    mock_scan.return_value = {}
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.dkim.score == 0
    assert resp.dkim.valid is False


# ---------------------------------------------------------------------------
# Test 6 — DMARC quarantine
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_dmarc_quarantine(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [
        _make_checkdmarc_result(
            dmarc_record="v=DMARC1; p=quarantine",
            dmarc_policy="quarantine",
        )
    ]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.dmarc.score == 70


# ---------------------------------------------------------------------------
# Test 7 — DMARC none
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_dmarc_none(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [
        _make_checkdmarc_result(
            dmarc_record="v=DMARC1; p=none",
            dmarc_policy="none",
        )
    ]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.dmarc.score == 30


# ---------------------------------------------------------------------------
# Test 8 — missing DMARC
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_missing_dmarc(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [
        _make_checkdmarc_result(dmarc_record=None, dmarc_valid=False, dmarc_policy="none")
    ]
    # Override the dmarc key entirely to simulate missing
    result = _make_checkdmarc_result()
    result["dmarc"] = {}
    mock_cd.check_domains.return_value = [result]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.dmarc.score == 0


# ---------------------------------------------------------------------------
# Test 9 — SPF excess DNS lookups (9 lookups → -20 deduction → 100 - 20 = 80)
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_spf_excess_lookups(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [_make_checkdmarc_result(spf_lookups=9)]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    # 9 lookups: excess = 9 - 7 = 2 → -20 from base 100 → 80
    assert resp.spf.score == 80


# ---------------------------------------------------------------------------
# Test 10 — no rDNS → overall deducted by 20
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_no_rdns(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.return_value = [_make_checkdmarc_result(reverse_dns_valid=False)]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.reverse_dns_valid is False
    # SPF=100, DKIM=100, DMARC=100 → base=100, -20 rDNS = 80
    assert resp.overall_score == 80


# ---------------------------------------------------------------------------
# Test 11 — no STARTTLS → overall deducted by 15
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_no_starttls(mock_cd: MagicMock) -> None:
    result = _make_checkdmarc_result(has_starttls=False)
    mock_cd.check_domains.return_value = [result]
    resp = check_domain(DnsCheckRequest(domain="example.com"))
    assert resp.has_starttls is False
    # SPF=100, DKIM=100, DMARC=100 → base=100, -15 STARTTLS = 85
    assert resp.overall_score == 85


# ---------------------------------------------------------------------------
# Test 12 — DNS Timeout handled gracefully
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_timeout(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.side_effect = Exception("Timeout")

    # Patch fallback resolver to also raise Timeout for all calls
    with patch("app.services.dns_checker.dns.resolver.Resolver") as mock_resolver_cls:
        mock_resolver = MagicMock()
        mock_resolver.resolve.side_effect = dns.resolver.Timeout
        mock_resolver_cls.return_value = mock_resolver

        resp = check_domain(DnsCheckRequest(domain="example.com"))

    assert resp.spf.valid is False
    assert resp.dkim.valid is False
    assert resp.dmarc.valid is False


# ---------------------------------------------------------------------------
# Test 13 — NXDOMAIN handled gracefully
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_check_domain_nxdomain(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.side_effect = Exception("NXDOMAIN")

    with patch("app.services.dns_checker.dns.resolver.Resolver") as mock_resolver_cls:
        mock_resolver = MagicMock()
        mock_resolver.resolve.side_effect = dns.resolver.NXDOMAIN
        mock_resolver_cls.return_value = mock_resolver

        resp = check_domain(DnsCheckRequest(domain="nonexistent.example"))

    assert resp.spf.valid is False
    assert resp.dkim.valid is False


# ---------------------------------------------------------------------------
# Test 14 — _scan_dkim_selectors returns correct dict
# ---------------------------------------------------------------------------


def test_scan_dkim_selectors() -> None:
    with patch("app.services.dns_checker.dns.resolver.Resolver") as mock_resolver_cls:
        mock_resolver = MagicMock()
        mock_resolver_cls.return_value = mock_resolver

        # Only "google" returns a result
        def fake_resolve(qname: str, rtype: str) -> list[MagicMock]:
            if "google" in qname:
                rdata = MagicMock()
                rdata.strings = [b"v=DKIM1; k=rsa; p=ABC123"]
                return [rdata]
            raise dns.resolver.NXDOMAIN

        mock_resolver.resolve.side_effect = fake_resolve

        result = _scan_dkim_selectors("example.com", ["google", "selector1", "default"], 5.0)

    assert "google" in result
    assert result["google"] == "v=DKIM1; k=rsa; p=ABC123"
    assert "selector1" not in result
    assert "default" not in result


# ---------------------------------------------------------------------------
# Test 15 — checkdmarc raises, falls back to dnspython individual lookups
# ---------------------------------------------------------------------------


@patch("app.services.dns_checker.checkdmarc")
def test_checkdmarc_fallback(mock_cd: MagicMock) -> None:
    mock_cd.check_domains.side_effect = RuntimeError("checkdmarc unavailable")

    with patch("app.services.dns_checker.dns.resolver.Resolver") as mock_resolver_cls:
        mock_resolver = MagicMock()
        mock_resolver_cls.return_value = mock_resolver

        def fake_resolve(qname: str, rtype: str) -> list[MagicMock]:
            if rtype == "TXT" and "._domainkey." not in qname and not qname.startswith("_dmarc"):
                # SPF lookup
                rdata = MagicMock()
                rdata.strings = [b"v=spf1 include:_spf.google.com -all"]
                return [rdata]
            if qname.startswith("_dmarc"):
                rdata = MagicMock()
                rdata.strings = [b"v=DMARC1; p=reject; rua=mailto:dmarc@example.com"]
                return [rdata]
            raise dns.resolver.NXDOMAIN

        mock_resolver.resolve.side_effect = fake_resolve

        resp = check_domain(DnsCheckRequest(domain="example.com", dkim_selectors=[]))

    # SPF record found via fallback
    assert resp.spf.record is not None
    assert resp.spf.valid is True
    # DMARC found via fallback
    assert resp.dmarc.record is not None
    assert resp.dmarc.valid is True
    assert resp.dmarc.policy == "reject"
