from datetime import datetime
from typing import Any

import checkdmarc
import dns.resolver

from app.schemas.dns import (
    DkimResult,
    DmarcResult,
    DnsCheckRequest,
    DnsCheckResponse,
    MxHost,
    SpfResult,
)


def _parse_spf(raw: dict[str, Any]) -> SpfResult:
    spf = raw.get("spf", {})
    if not spf:
        return SpfResult()

    record: str | None = spf.get("record")
    valid: bool = spf.get("valid", False)
    dns_lookups: int = spf.get("dns_lookups", 0)
    warnings: list[str] = spf.get("warnings", [])

    score = 0
    if valid and record:
        record_lower = record.lower()
        if "-all" in record_lower:
            score = 100
        elif "~all" in record_lower:
            score = 70
        elif "?all" in record_lower:
            score = 30
        else:
            score = 50
        # Deduct 10 per DNS lookup above 7
        excess = max(0, dns_lookups - 7)
        score = max(0, score - excess * 10)

    return SpfResult(
        record=record,
        valid=valid,
        dns_lookups=dns_lookups,
        warnings=warnings,
        score=score,
    )


def _scan_dkim_selectors(domain: str, selectors: list[str], timeout: float) -> dict[str, str]:
    found: dict[str, str] = {}
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout

    for sel in selectors:
        qname = f"{sel}._domainkey.{domain}"
        try:
            answers = resolver.resolve(qname, "TXT")
            parts: list[str] = []
            for rdata in answers:
                for string in rdata.strings:
                    parts.append(string.decode("utf-8", errors="replace"))
            record_str = "".join(parts)
            if record_str:
                found[sel] = record_str
        except (
            dns.resolver.NXDOMAIN,
            dns.resolver.NoAnswer,
            dns.resolver.NoNameservers,
            dns.resolver.Timeout,
        ):
            continue

    return found


def _parse_dkim(
    raw: dict[str, Any],
    domain: str,
    selectors: list[str],
    timeout: float,
) -> DkimResult:
    dkim = raw.get("dkim", {})
    records: dict[str, str] = {}

    # Extract records from checkdmarc result
    if isinstance(dkim, dict):
        for sel, sel_data in dkim.items():
            if isinstance(sel_data, dict):
                rec = sel_data.get("record") or sel_data.get("public_key")
                if rec:
                    records[sel] = str(rec)
            elif isinstance(sel_data, str) and sel_data:
                records[sel] = sel_data

    # Supplement with dnspython fallback scan for any selectors not yet found
    missing = [s for s in selectors if s not in records]
    if missing:
        extra = _scan_dkim_selectors(domain, missing, timeout)
        records.update(extra)

    selectors_found = list(records.keys())
    valid = len(selectors_found) > 0
    score = 100 if valid else 0

    return DkimResult(
        records=records,
        valid=valid,
        selectors_found=selectors_found,
        score=score,
    )


def _parse_dmarc(raw: dict[str, Any]) -> DmarcResult:
    dmarc = raw.get("dmarc", {})
    if not dmarc:
        return DmarcResult()

    record: str | None = dmarc.get("record")
    valid: bool = dmarc.get("valid", False)
    tags: dict[str, Any] = dmarc.get("tags", {})

    policy: str | None = None
    subdomain_policy: str | None = None
    pct: int = 100
    rua: str | None = None

    if tags:
        p_tag = tags.get("p", {})
        if isinstance(p_tag, dict):
            policy = p_tag.get("value")
        elif isinstance(p_tag, str):
            policy = p_tag

        sp_tag = tags.get("sp", {})
        if isinstance(sp_tag, dict):
            subdomain_policy = sp_tag.get("value")
        elif isinstance(sp_tag, str):
            subdomain_policy = sp_tag

        pct_tag = tags.get("pct", {})
        if isinstance(pct_tag, dict):
            pct = int(pct_tag.get("value", 100))
        elif isinstance(pct_tag, (int, str)):
            pct = int(pct_tag)

        rua_tag = tags.get("rua", {})
        if isinstance(rua_tag, dict):
            rua_val = rua_tag.get("value")
            if isinstance(rua_val, list):
                rua = ", ".join(str(r) for r in rua_val)
            elif rua_val:
                rua = str(rua_val)
        elif isinstance(rua_tag, str):
            rua = rua_tag
    else:
        policy = dmarc.get("policy") or dmarc.get("p")
        subdomain_policy = dmarc.get("subdomain_policy") or dmarc.get("sp")
        pct = int(dmarc.get("pct", 100))
        rua = dmarc.get("rua")

    score = 0
    if valid and policy:
        policy_lower = policy.lower()
        if policy_lower == "reject":
            score = 100
        elif policy_lower == "quarantine":
            score = 70
        elif policy_lower == "none":
            score = 30

    return DmarcResult(
        record=record,
        valid=valid,
        policy=policy,
        subdomain_policy=subdomain_policy,
        pct=pct,
        rua=rua,
        score=score,
    )


def _parse_mx(raw: dict[str, Any]) -> tuple[list[MxHost], bool]:
    mx_data = raw.get("mx", {})
    hosts_raw: list[dict[str, Any]] = []

    if isinstance(mx_data, dict):
        hosts_raw = mx_data.get("hosts", [])

    mx_hosts: list[MxHost] = []
    has_starttls = False

    for h in hosts_raw:
        preference = int(h.get("preference", 0))
        hostname = str(h.get("hostname", ""))
        tls = bool(h.get("starttls", False) or h.get("tls", False))
        if tls:
            has_starttls = True
        mx_hosts.append(MxHost(preference=preference, hostname=hostname, tls=tls))

    return mx_hosts, has_starttls


def _compute_overall_score(
    spf: SpfResult,
    dkim: DkimResult,
    dmarc: DmarcResult,
    has_starttls: bool,
    reverse_dns_valid: bool,
) -> int:
    base = (spf.score + dkim.score + dmarc.score) // 3
    if not reverse_dns_valid:
        base -= 20
    if not has_starttls:
        base -= 15
    return max(0, min(100, base))


def _fallback_check(domain: str, timeout: float) -> dict[str, Any]:
    """Fallback to raw dnspython when checkdmarc fails entirely."""
    result: dict[str, Any] = {"spf": {}, "dkim": {}, "dmarc": {}, "mx": {}}
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout

    # SPF
    try:
        answers = resolver.resolve(domain, "TXT")
        for rdata in answers:
            for string in rdata.strings:
                decoded = string.decode("utf-8", errors="replace")
                if decoded.startswith("v=spf1"):
                    result["spf"] = {"record": decoded, "valid": True, "dns_lookups": 0}
                    break
    except (
        dns.resolver.NXDOMAIN,
        dns.resolver.NoAnswer,
        dns.resolver.NoNameservers,
        dns.resolver.Timeout,
    ):
        pass

    # DMARC
    try:
        answers = resolver.resolve(f"_dmarc.{domain}", "TXT")
        for rdata in answers:
            for string in rdata.strings:
                decoded = string.decode("utf-8", errors="replace")
                if decoded.startswith("v=DMARC1"):
                    policy = None
                    for part in decoded.split(";"):
                        part = part.strip()
                        if part.startswith("p="):
                            policy = part[2:].strip()
                    result["dmarc"] = {
                        "record": decoded,
                        "valid": True,
                        "policy": policy,
                        "tags": {},
                    }
                    break
    except (
        dns.resolver.NXDOMAIN,
        dns.resolver.NoAnswer,
        dns.resolver.NoNameservers,
        dns.resolver.Timeout,
    ):
        pass

    # MX
    try:
        answers = resolver.resolve(domain, "MX")
        hosts: list[dict[str, Any]] = []
        for rdata in answers:
            hosts.append(
                {
                    "preference": int(rdata.preference),
                    "hostname": str(rdata.exchange).rstrip("."),
                    "starttls": False,
                }
            )
        result["mx"] = {"hosts": hosts}
    except (
        dns.resolver.NXDOMAIN,
        dns.resolver.NoAnswer,
        dns.resolver.NoNameservers,
        dns.resolver.Timeout,
    ):
        pass

    return result


def check_domain(request: DnsCheckRequest) -> DnsCheckResponse:
    domain = request.domain.lower().strip()
    raw: dict[str, Any] = {}
    reverse_dns_valid = False
    dnssec_enabled = False

    try:
        results = checkdmarc.check_domains(
            domains=[domain],
            skip_tls=request.skip_tls,
            timeout=request.timeout,
        )
        if isinstance(results, list) and results:
            raw = results[0] if isinstance(results[0], dict) else {}
        elif isinstance(results, dict):
            raw = results

        reverse_dns_valid = bool(raw.get("reverse_dns_valid", False))
        dnssec_enabled = bool(
            raw.get("dnssec", {}).get("valid", False)
            if isinstance(raw.get("dnssec"), dict)
            else raw.get("dnssec_enabled", False)
        )
    except Exception:
        raw = _fallback_check(domain, request.timeout)

    spf = _parse_spf(raw)
    dkim = _parse_dkim(raw, domain, request.dkim_selectors, request.timeout)
    dmarc = _parse_dmarc(raw)
    mx_hosts, has_starttls = _parse_mx(raw)
    overall_score = _compute_overall_score(spf, dkim, dmarc, has_starttls, reverse_dns_valid)

    return DnsCheckResponse(
        domain=domain,
        checked_at=datetime.utcnow(),
        spf=spf,
        dkim=dkim,
        dmarc=dmarc,
        mx_hosts=mx_hosts,
        has_starttls=has_starttls,
        reverse_dns_valid=reverse_dns_valid,
        dnssec_enabled=dnssec_enabled,
        overall_score=overall_score,
    )
