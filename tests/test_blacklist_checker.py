"""Tests for app/services/blacklist_checker.py.

Strategy:
  - _SpamhausIpProvider / _SpamhausDomainProvider: direct unit tests of
    process_response() with mock aiodns-style objects.
  - check_single_dnsbl: patch dns.resolver.Resolver to avoid live DNS.
  - check_ip_blacklists / check_domain_blacklists: patch pydnsbl checker
    classes to avoid live DNS and event-loop setup issues.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import dns.exception
import dns.resolver

from app.services.blacklist_checker import (
    DOMAIN_PROVIDERS,
    IP_PROVIDERS,
    DomainBlacklistResult,
    IpBlacklistResult,
    _SpamhausDomainProvider,
    _SpamhausIpProvider,
    check_domain_blacklists,
    check_ip_blacklists,
    check_single_dnsbl,
)

# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------


class _MockDnsResult:
    """Mimics an aiodns A-record result (only .host is needed)."""

    def __init__(self, host: str) -> None:
        self.host = host


def _ip_dns_results(*codes: str) -> list[_MockDnsResult]:
    return [_MockDnsResult(c) for c in codes]


def _make_mock_ip_raw(
    detected_by: dict[str, list[str]],
    num_providers: int | None = None,
    failed_hosts: list[str] | None = None,
) -> MagicMock:
    """Build a mock pydnsbl DNSBLResult for IP checks."""
    raw = MagicMock()
    raw.detected_by = detected_by
    raw.providers = [MagicMock()] * (
        num_providers if num_providers is not None else len(IP_PROVIDERS)
    )
    raw.failed_providers = [MagicMock(host=h) for h in (failed_hosts or [])]
    return raw


def _make_mock_domain_raw(
    detected_by: dict[str, list[str]],
    failed_hosts: list[str] | None = None,
) -> MagicMock:
    """Build a mock pydnsbl DNSBLResult for domain checks."""
    raw = MagicMock()
    raw.detected_by = detected_by
    raw.providers = [MagicMock()] * len(DOMAIN_PROVIDERS)
    raw.failed_providers = [MagicMock(host=h) for h in (failed_hosts or [])]
    return raw


# ---------------------------------------------------------------------------
# _SpamhausIpProvider unit tests
# ---------------------------------------------------------------------------


class TestSpamhausIpProvider:
    provider = _SpamhausIpProvider()

    def test_host_is_zen(self) -> None:
        assert self.provider.host == "zen.spamhaus.org"

    def test_sbl_code_returns_spam(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.0.0.2")) == {"spam"}

    def test_css_code_returns_spam(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.0.0.3")) == {"spam"}

    def test_drop_code_returns_spam(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.0.0.9")) == {"spam"}

    def test_xbl_codes_return_exploits(self) -> None:
        for code in ("127.0.0.4", "127.0.0.5", "127.0.0.6", "127.0.0.7"):
            result = self.provider.process_response(_ip_dns_results(code))
            assert result == {"exploits"}, f"expected exploits for {code}"

    def test_pbl_codes_return_dynamic_ip(self) -> None:
        result = self.provider.process_response(_ip_dns_results("127.0.0.10", "127.0.0.11"))
        assert result == {"dynamic_ip"}

    def test_error_code_252_filtered(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.255.255.252")) == set()

    def test_error_code_253_filtered(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.255.255.253")) == set()

    def test_error_code_254_filtered(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.255.255.254")) == set()

    def test_error_code_255_filtered(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.255.255.255")) == set()

    def test_real_code_mixed_with_error_code(self) -> None:
        """A real SBL hit alongside an error code → only spam kept."""
        result = self.provider.process_response(_ip_dns_results("127.0.0.2", "127.255.255.254"))
        assert result == {"spam"}

    def test_empty_response(self) -> None:
        assert self.provider.process_response([]) == set()

    def test_unknown_code(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.0.0.99")) == {"unknown"}


# ---------------------------------------------------------------------------
# _SpamhausDomainProvider unit tests
# ---------------------------------------------------------------------------


class TestSpamhausDomainProvider:
    provider = _SpamhausDomainProvider()

    def test_host_is_dbl(self) -> None:
        assert self.provider.host == "dbl.spamhaus.org"

    def test_spam_domain_code(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.0.1.2")) == {"spam"}

    def test_phish_domain_code(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.0.1.4")) == {"phish"}

    def test_malware_domain_code(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.0.1.5")) == {"malware"}

    def test_error_code_filtered(self) -> None:
        assert self.provider.process_response(_ip_dns_results("127.255.255.252")) == set()

    def test_all_error_codes_filtered(self) -> None:
        result = self.provider.process_response(
            _ip_dns_results("127.255.255.252", "127.255.255.255")
        )
        assert result == set()

    def test_real_and_error_mixed(self) -> None:
        result = self.provider.process_response(_ip_dns_results("127.0.1.2", "127.255.255.254"))
        assert result == {"spam"}

    def test_abused_spam_code(self) -> None:
        result = self.provider.process_response(_ip_dns_results("127.0.1.102"))
        assert result == {"abused", "spam"}


# ---------------------------------------------------------------------------
# check_single_dnsbl tests
# ---------------------------------------------------------------------------


class TestCheckSingleDnsbl:
    def test_not_listed_nxdomain(self) -> None:
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.side_effect = dns.resolver.NXDOMAIN()
            mock_cls.return_value = mock_resolver

            result = check_single_dnsbl("1.2.3.4", "zen.spamhaus.org")

        assert result is None

    def test_not_listed_no_answer(self) -> None:
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.side_effect = dns.resolver.NoAnswer()
            mock_cls.return_value = mock_resolver

            result = check_single_dnsbl("1.2.3.4", "b.barracudacentral.org")

        assert result is None

    def test_listed_returns_dict(self) -> None:
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.return_value = ["127.0.0.2"]
            mock_cls.return_value = mock_resolver

            result = check_single_dnsbl("198.51.100.1", "zen.spamhaus.org")

        assert result is not None
        assert result["listed"] is True
        assert result["return_codes"] == ["127.0.0.2"]
        assert result["dnsbl"] == "zen.spamhaus.org"

    def test_spamhaus_error_code_252_returns_none(self) -> None:
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.return_value = ["127.255.255.252"]
            mock_cls.return_value = mock_resolver

            result = check_single_dnsbl("8.8.8.8", "zen.spamhaus.org")

        assert result is None

    def test_spamhaus_error_code_255_returns_none(self) -> None:
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.return_value = ["127.255.255.255"]
            mock_cls.return_value = mock_resolver

            result = check_single_dnsbl("1.1.1.1", "zen.spamhaus.org")

        assert result is None

    def test_dns_timeout_returns_none(self) -> None:
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.side_effect = dns.exception.Timeout()
            mock_cls.return_value = mock_resolver

            result = check_single_dnsbl("1.2.3.4", "zen.spamhaus.org")

        assert result is None

    def test_timeout_parameter_sets_lifetime(self) -> None:
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.side_effect = dns.resolver.NXDOMAIN()
            mock_cls.return_value = mock_resolver

            check_single_dnsbl("1.2.3.4", "zen.spamhaus.org", timeout=10)

        assert mock_resolver.lifetime == 10.0

    def test_ip_reversed_in_query(self) -> None:
        """Verify the query uses the reversed IP as required by DNSBL protocol."""
        with patch("dns.resolver.Resolver") as mock_cls:
            mock_resolver = MagicMock()
            mock_resolver.resolve.side_effect = dns.resolver.NXDOMAIN()
            mock_cls.return_value = mock_resolver

            check_single_dnsbl("1.2.3.4", "zen.spamhaus.org")

        query: str = mock_resolver.resolve.call_args[0][0]
        assert query.startswith("4.3.2.1.")
        assert "zen.spamhaus.org" in query


# ---------------------------------------------------------------------------
# check_ip_blacklists tests  (pydnsbl mocked)
# ---------------------------------------------------------------------------


async def test_check_ip_blacklists_clean() -> None:
    raw = _make_mock_ip_raw(detected_by={})

    with patch("pydnsbl.DNSBLIpChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_ip_blacklists("203.0.113.1")

    assert isinstance(result, IpBlacklistResult)
    assert result.blacklisted is False
    assert result.clean is True
    assert result.listed_count == 0
    assert result.listings == []
    assert result.failed_providers == []


async def test_check_ip_blacklists_listed() -> None:
    raw = _make_mock_ip_raw(detected_by={"zen.spamhaus.org": ["spam"]})

    with patch("pydnsbl.DNSBLIpChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_ip_blacklists("198.51.100.1")

    assert result.blacklisted is True
    assert result.clean is False
    assert result.listed_count == 1
    assert result.listings[0].dnsbl == "zen.spamhaus.org"
    assert "spam" in result.listings[0].categories


async def test_check_ip_blacklists_multiple_listings() -> None:
    raw = _make_mock_ip_raw(
        detected_by={
            "zen.spamhaus.org": ["spam"],
            "b.barracudacentral.org": ["unknown"],
        }
    )

    with patch("pydnsbl.DNSBLIpChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_ip_blacklists("198.51.100.2")

    assert result.listed_count == 2


async def test_check_ip_blacklists_spamhaus_error_codes_filtered() -> None:
    """Empty categories list = _SpamhausIpProvider filtered out error codes."""
    raw = _make_mock_ip_raw(detected_by={"zen.spamhaus.org": []})

    with patch("pydnsbl.DNSBLIpChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_ip_blacklists("8.8.8.8")

    assert result.blacklisted is False
    assert result.clean is True
    assert result.listed_count == 0


async def test_check_ip_blacklists_failed_providers_reported() -> None:
    raw = _make_mock_ip_raw(
        detected_by={},
        failed_hosts=["bl.spamcop.net", "psbl.surriel.com"],
    )

    with patch("pydnsbl.DNSBLIpChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_ip_blacklists("10.0.0.1")

    assert "bl.spamcop.net" in result.failed_providers
    assert "psbl.surriel.com" in result.failed_providers
    assert result.blacklisted is False


async def test_check_ip_blacklists_total_lists_checked() -> None:
    raw = _make_mock_ip_raw(detected_by={}, num_providers=6)

    with patch("pydnsbl.DNSBLIpChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_ip_blacklists("1.2.3.4")

    assert result.total_lists_checked == 6


async def test_check_ip_blacklists_categories_sorted() -> None:
    raw = _make_mock_ip_raw(detected_by={"dnsbl.sorbs.net": ["unknown", "spam"]})

    with patch("pydnsbl.DNSBLIpChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_ip_blacklists("198.51.100.3")

    assert result.listings[0].categories == sorted(["unknown", "spam"])


# ---------------------------------------------------------------------------
# check_domain_blacklists tests  (pydnsbl mocked)
# ---------------------------------------------------------------------------


async def test_check_domain_blacklists_clean() -> None:
    raw = _make_mock_domain_raw(detected_by={})

    with patch("pydnsbl.DNSBLDomainChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_domain_blacklists("clean-domain.com")

    assert isinstance(result, DomainBlacklistResult)
    assert result.blacklisted is False
    assert result.clean is True
    assert result.listed_count == 0
    assert result.domain == "clean-domain.com"


async def test_check_domain_blacklists_listed() -> None:
    raw = _make_mock_domain_raw(detected_by={"dbl.spamhaus.org": ["spam"]})

    with patch("pydnsbl.DNSBLDomainChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_domain_blacklists("suspicious-domain.xyz")

    assert result.blacklisted is True
    assert result.clean is False
    assert result.listed_count == 1
    assert result.listings[0].dnsbl == "dbl.spamhaus.org"
    assert "spam" in result.listings[0].categories


async def test_check_domain_blacklists_failed_providers() -> None:
    raw = _make_mock_domain_raw(detected_by={}, failed_hosts=["multi.surbl.org"])

    with patch("pydnsbl.DNSBLDomainChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_domain_blacklists("example.com")

    assert "multi.surbl.org" in result.failed_providers


async def test_check_domain_blacklists_empty_categories_filtered() -> None:
    """Empty categories (error codes filtered) → not listed."""
    raw = _make_mock_domain_raw(detected_by={"dbl.spamhaus.org": []})

    with patch("pydnsbl.DNSBLDomainChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_domain_blacklists("example.com")

    assert result.blacklisted is False
    assert result.listed_count == 0


async def test_check_domain_blacklists_total_lists_checked() -> None:
    raw = _make_mock_domain_raw(detected_by={})

    with patch("pydnsbl.DNSBLDomainChecker") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.check_async = AsyncMock(return_value=raw)
        mock_cls.return_value = mock_instance

        result = await check_domain_blacklists("example.com")

    assert result.total_lists_checked == len(DOMAIN_PROVIDERS)


# ---------------------------------------------------------------------------
# Provider list sanity checks
# ---------------------------------------------------------------------------


def test_ip_providers_contains_required_dnsbls() -> None:
    hosts = [p.host for p in IP_PROVIDERS]
    assert "zen.spamhaus.org" in hosts
    assert "b.barracudacentral.org" in hosts
    assert "bl.spamcop.net" in hosts
    assert "dnsbl.sorbs.net" in hosts
    assert "dnsbl-1.uceprotect.net" in hosts
    assert "psbl.surriel.com" in hosts


def test_domain_providers_contains_required_dnsbls() -> None:
    hosts = [p.host for p in DOMAIN_PROVIDERS]
    assert "dbl.spamhaus.org" in hosts
    assert "multi.surbl.org" in hosts


def test_ip_providers_spamhaus_uses_custom_class() -> None:
    zen = next(p for p in IP_PROVIDERS if p.host == "zen.spamhaus.org")
    assert isinstance(zen, _SpamhausIpProvider)


def test_domain_providers_spamhaus_uses_custom_class() -> None:
    dbl = next(p for p in DOMAIN_PROVIDERS if p.host == "dbl.spamhaus.org")
    assert isinstance(dbl, _SpamhausDomainProvider)
