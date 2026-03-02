"""Blacklist/DNSBL monitoring service for InboxPilot.

Primary: pydnsbl async bulk checker.
Fallback: manual dns.resolver query for custom list selection.

DNSBLs checked (ordered by impact):
  Tier 1 IP:     zen.spamhaus.org, b.barracudacentral.org, bl.spamcop.net
  Tier 2 IP:     dnsbl.sorbs.net, dnsbl-1.uceprotect.net, psbl.surriel.com
  Tier 3 domain: dbl.spamhaus.org, multi.surbl.org

Spamhaus caveat: 127.255.255.252-255 are error codes (triggered when using
public resolvers like 8.8.8.8). These are filtered and NOT treated as listings.
"""

from __future__ import annotations

import asyncio
from typing import Any

import dns.exception
import dns.resolver
import pydnsbl
from pydantic import BaseModel
from pydnsbl.providers import Provider

# ---------------------------------------------------------------------------
# Output schemas
# ---------------------------------------------------------------------------


class BlacklistListing(BaseModel):
    """A single DNSBL listing for an IP or domain."""

    dnsbl: str
    return_codes: list[str]
    categories: list[str]


class IpBlacklistResult(BaseModel):
    """Result of checking an IP against IP-targeted DNSBLs."""

    ip_address: str
    blacklisted: bool
    total_lists_checked: int
    listed_count: int
    listings: list[BlacklistListing]
    failed_providers: list[str]
    clean: bool


class DomainBlacklistResult(BaseModel):
    """Result of checking a domain against domain-targeted DNSBLs."""

    domain: str
    blacklisted: bool
    total_lists_checked: int
    listed_count: int
    listings: list[BlacklistListing]
    failed_providers: list[str]
    clean: bool


# ---------------------------------------------------------------------------
# Custom DNSBL providers  (filter Spamhaus error codes)
# ---------------------------------------------------------------------------


class _SpamhausIpProvider(Provider):
    """Spamhaus ZEN provider that filters error codes (127.255.255.x).

    Per Spamhaus documentation:
      127.0.0.2 / 127.0.0.3  = SBL/CSS (spam source)        — CRITICAL
      127.0.0.4 – 127.0.0.7  = XBL (compromised hosts)      — HIGH
      127.0.0.9               = DROP (hijacked netblocks)    — CRITICAL
      127.0.0.10 / 127.0.0.11 = PBL (dynamic/residential)   — MEDIUM
      127.255.255.252-255     = Error codes (public resolver) — NOT a listing
    """

    _SEVERITY_MAP: dict[str, str] = {
        "127.0.0.2": "spam",
        "127.0.0.3": "spam",
        "127.0.0.9": "spam",
        "127.0.0.4": "exploits",
        "127.0.0.5": "exploits",
        "127.0.0.6": "exploits",
        "127.0.0.7": "exploits",
        "127.0.0.10": "dynamic_ip",
        "127.0.0.11": "dynamic_ip",
    }

    def __init__(self) -> None:
        super().__init__(host="zen.spamhaus.org")

    def process_response(self, response: Any) -> set[str]:
        categories: set[str] = set()
        for result in response:
            code = str(result.host)
            if code.startswith("127.255.255"):
                # Public-resolver error code — not a real listing; skip.
                continue
            categories.add(self._SEVERITY_MAP.get(code, "unknown"))
        return categories


class _SpamhausDomainProvider(Provider):
    """Spamhaus DBL provider that filters error codes (127.255.255.x).

    Per Spamhaus DBL documentation:
      127.0.1.2   = spam domain        127.0.1.4   = phishing
      127.0.1.5   = malware            127.0.1.6   = botnet C&C
      127.0.1.102-106 = abused legit domains (spam/phish/malware/cnc)
      127.255.255.x = Error codes — NOT a listing
    """

    _CATEGORY_MAP: dict[str, set[str]] = {
        "127.0.1.2": {"spam"},
        "127.0.1.4": {"phish"},
        "127.0.1.5": {"malware"},
        "127.0.1.6": {"cnc"},
        "127.0.1.102": {"abused", "spam"},
        "127.0.1.103": {"abused", "spam"},
        "127.0.1.104": {"abused", "phish"},
        "127.0.1.105": {"abused", "malware"},
        "127.0.1.106": {"abused", "cnc"},
    }

    def __init__(self) -> None:
        super().__init__(host="dbl.spamhaus.org")

    def process_response(self, response: Any) -> set[str]:
        categories: set[str] = set()
        for result in response:
            code = str(result.host)
            if code.startswith("127.255.255"):
                continue
            categories.update(self._CATEGORY_MAP.get(code, {"unknown"}))
        return categories


# ---------------------------------------------------------------------------
# Ordered provider lists  (Tier 1 → Tier 3)
# ---------------------------------------------------------------------------

IP_PROVIDERS: list[Provider] = [
    # Tier 1
    _SpamhausIpProvider(),
    Provider("b.barracudacentral.org"),
    Provider("bl.spamcop.net"),
    # Tier 2
    Provider("dnsbl.sorbs.net"),
    Provider("dnsbl-1.uceprotect.net"),
    Provider("psbl.surriel.com"),
]

DOMAIN_PROVIDERS: list[Provider] = [
    # Tier 3 (domain)
    _SpamhausDomainProvider(),
    Provider("multi.surbl.org"),
]


# ---------------------------------------------------------------------------
# Service functions
# ---------------------------------------------------------------------------


async def check_ip_blacklists(ip: str, timeout: int = 5) -> IpBlacklistResult:
    """Check an IP against Tier 1–2 DNSBLs using pydnsbl (async bulk check).

    Spamhaus error codes (127.255.255.x) are filtered by _SpamhausIpProvider so
    public-resolver false positives do not produce spurious listings.
    """
    loop = asyncio.get_running_loop()
    checker = pydnsbl.DNSBLIpChecker(providers=IP_PROVIDERS, timeout=timeout, loop=loop)
    raw = await checker.check_async(ip)

    listings: list[BlacklistListing] = []
    for dnsbl_host, categories in raw.detected_by.items():
        # Empty categories means all return codes were filtered (e.g. Spamhaus errors).
        if not categories:
            continue
        listings.append(
            BlacklistListing(
                dnsbl=dnsbl_host,
                return_codes=[],  # pydnsbl exposes categories, not raw return codes
                categories=sorted(categories),
            )
        )

    failed = [p.host for p in raw.failed_providers]
    blacklisted = len(listings) > 0

    return IpBlacklistResult(
        ip_address=ip,
        blacklisted=blacklisted,
        total_lists_checked=len(raw.providers),
        listed_count=len(listings),
        listings=listings,
        failed_providers=failed,
        clean=not blacklisted,
    )


async def check_domain_blacklists(domain: str, timeout: int = 5) -> DomainBlacklistResult:
    """Check a domain against Tier 3 domain DNSBLs using pydnsbl."""
    loop = asyncio.get_running_loop()
    checker = pydnsbl.DNSBLDomainChecker(providers=DOMAIN_PROVIDERS, timeout=timeout, loop=loop)
    raw = await checker.check_async(domain)

    listings: list[BlacklistListing] = []
    for dnsbl_host, categories in raw.detected_by.items():
        if not categories:
            continue
        listings.append(
            BlacklistListing(
                dnsbl=dnsbl_host,
                return_codes=[],
                categories=sorted(categories),
            )
        )

    failed = [p.host for p in raw.failed_providers]
    blacklisted = len(listings) > 0

    return DomainBlacklistResult(
        domain=domain,
        blacklisted=blacklisted,
        total_lists_checked=len(raw.providers),
        listed_count=len(listings),
        listings=listings,
        failed_providers=failed,
        clean=not blacklisted,
    )


def check_single_dnsbl(ip: str, dnsbl: str, timeout: int = 5) -> dict[str, Any] | None:
    """Manual DNSBL query for custom list selection (sync fallback).

    Useful when querying a specific DNSBL not covered by pydnsbl's default
    provider set, or as a targeted verification step.

    Args:
        ip:      IPv4 address to check.
        dnsbl:   DNSBL hostname (e.g. "zen.spamhaus.org").
        timeout: Total query lifetime in seconds (default 5).

    Returns:
        None  — IP not listed, or a Spamhaus error code was returned.
        dict  — {"listed": True, "return_codes": [...], "dnsbl": dnsbl}

    All DNS exceptions are caught; never raises.
    """
    reversed_ip = ".".join(reversed(ip.split(".")))
    query = f"{reversed_ip}.{dnsbl}"
    resolver = dns.resolver.Resolver()
    resolver.lifetime = float(timeout)
    try:
        answers = resolver.resolve(query, "A")
        codes = [str(r) for r in answers]
        # 127.255.255.252-255 are Spamhaus error codes, not real listings.
        if any(c.startswith("127.255.255") for c in codes):
            return None
        return {"listed": True, "return_codes": codes, "dnsbl": dnsbl}
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return None  # Not listed
    except dns.exception.DNSException:
        return None  # Timeout or other resolver failure
