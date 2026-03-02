"""LLM diagnostic analyzer service for InboxPilot.

Assembles structured JSON from all data-collection service outputs and sends
it to the Claude API to produce a Pydantic-validated DiagnosticReport with
plain-English findings and recommendations.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Any

import anthropic
from pydantic import ValidationError

from app.config import get_settings
from app.schemas.diagnostics import DiagnosticReport, Finding
from app.schemas.dns import DnsCheckResponse
from app.schemas.inbox_placement import InboxTestResponse
from app.services.blacklist_checker import DomainBlacklistResult, IpBlacklistResult
from app.services.dmarc_parser import IngestResult
from app.services.spam_scorer import SpamResult

# ---------------------------------------------------------------------------
# System prompt (from docs/schemas.md)
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are an expert email deliverability analyst. Analyze the JSON diagnostic data and produce
actionable recommendations.

## Severity Classification
- CRITICAL: SPF fail + DMARC reject, listed on Spamhaus/Barracuda, SpamAssassin >5.0
- HIGH: DKIM not configured, DMARC policy=none, 2+ blacklist listings
- MEDIUM: SPF softfail, relaxed alignment, SpamAssassin 2.0-5.0
- LOW: Missing optional records, minor content triggers

Respond ONLY with valid JSON matching the DiagnosticReport schema. No markdown, no preamble.\
"""


# ---------------------------------------------------------------------------
# Assembler — pure function, no I/O
# ---------------------------------------------------------------------------


def assemble_diagnostic_payload(
    domain: str,
    sending_ips: list[str],
    dns: DnsCheckResponse,
    blacklist_ip: IpBlacklistResult | None = None,
    blacklist_domain: DomainBlacklistResult | None = None,
    spam: SpamResult | None = None,
    inbox: InboxTestResponse | None = None,
    dmarc: IngestResult | None = None,
) -> dict[str, Any]:
    """Combine all service outputs into the LLM input JSON schema.

    Sections whose corresponding input is ``None`` are omitted so that
    partial diagnostics (e.g. DNS-only) remain valid.
    """
    spf_status: str
    if dns.spf.record is None:
        spf_status = "missing"
    elif dns.spf.valid:
        spf_status = "pass"
    else:
        spf_status = "fail"

    dkim_status: str
    if not dns.dkim.selectors_found:
        dkim_status = "missing"
    elif dns.dkim.valid:
        dkim_status = "pass"
    else:
        dkim_status = "fail"

    dmarc_status: str
    if dns.dmarc.record is None:
        dmarc_status = "missing"
    elif dns.dmarc.valid:
        dmarc_status = "pass"
    else:
        dmarc_status = "fail"

    payload: dict[str, Any] = {
        "domain": domain,
        "checked_at": datetime.now(UTC).isoformat(),
        "authentication": {
            "spf": {
                "status": spf_status,
                "record": dns.spf.record,
                "dns_lookups": dns.spf.dns_lookups,
                "warnings": dns.spf.warnings,
            },
            "dkim": {
                "status": dkim_status,
                "selectors_found": dns.dkim.selectors_found,
            },
            "dmarc": {
                "status": dmarc_status,
                "record": dns.dmarc.record,
                "policy": dns.dmarc.policy,
                "subdomain_policy": dns.dmarc.subdomain_policy,
                "pct": dns.dmarc.pct,
                "rua_configured": dns.dmarc.rua is not None,
            },
        },
        "infrastructure": {
            "mx_records": [
                {"preference": mx.preference, "host": mx.hostname, "tls": mx.tls}
                for mx in dns.mx_hosts
            ],
            "reverse_dns": "pass" if dns.reverse_dns_valid else "fail",
            "has_starttls": dns.has_starttls,
            "dnssec": dns.dnssec_enabled,
            "sending_ips": sending_ips,
        },
    }

    if blacklist_ip is not None or blacklist_domain is not None:
        listed_on: list[dict[str, Any]] = []
        total_checked = 0
        listed_count = 0

        if blacklist_ip is not None:
            total_checked += blacklist_ip.total_lists_checked
            listed_count += blacklist_ip.listed_count
            for listing in blacklist_ip.listings:
                listed_on.append({"list": listing.dnsbl, "categories": listing.categories})

        if blacklist_domain is not None:
            total_checked += blacklist_domain.total_lists_checked
            listed_count += blacklist_domain.listed_count
            for listing in blacklist_domain.listings:
                listed_on.append({"list": listing.dnsbl, "categories": listing.categories})

        payload["blacklists"] = {
            "total_checked": total_checked,
            "listed_on": listed_on,
            "clean_count": total_checked - listed_count,
        }

    if spam is not None:
        top_rules = sorted(spam["rules"], key=lambda r: r["score"], reverse=True)[:5]
        payload["spam_analysis"] = {
            "spamassassin_score": spam["score"],
            "threshold": spam["threshold"],
            "is_spam": spam["is_spam"],
            "top_rules": [
                {"rule": r["rule"], "score": r["score"], "description": r["description"]}
                for r in top_rules
            ],
        }

    if inbox is not None:
        by_provider: dict[str, Any] = {}
        for result in inbox.results:
            by_provider[result.provider] = {
                "placement": result.placement,
                "latency_seconds": result.latency_seconds,
            }
        missing_rate = (
            (inbox.missing_count / inbox.total_seeds * 100) if inbox.total_seeds > 0 else 0.0
        )
        payload["inbox_placement"] = {
            "inbox_rate": inbox.inbox_rate,
            "spam_rate": inbox.spam_rate,
            "missing_rate": missing_rate,
            "by_provider": by_provider,
        }

    if dmarc is not None:
        pass_rate = (
            (dmarc["pass_count"] / dmarc["total_messages"] * 100)
            if dmarc["total_messages"] > 0
            else 0.0
        )
        payload["dmarc_report_summary"] = {
            "total_messages": dmarc["total_messages"],
            "pass_count": dmarc["pass_count"],
            "fail_count": dmarc["fail_count"],
            "pass_rate": round(pass_rate, 2),
        }

    return payload


# ---------------------------------------------------------------------------
# LLM analysis
# ---------------------------------------------------------------------------


def _strip_markdown_fencing(text: str) -> str:
    """Remove markdown code fences that LLMs sometimes add despite instructions."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


async def analyze_diagnostic(diagnostic_data: dict[str, Any]) -> DiagnosticReport:
    """Send diagnostic JSON to Claude and return a validated DiagnosticReport.

    Retry behaviour:
    - On ``ValidationError`` / ``JSONDecodeError``: send one correction prompt.
    - On ``anthropic.APIError``: return a deterministic fallback report.
    """
    settings = get_settings()
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    user_message = json.dumps(diagnostic_data, indent=2)

    try:
        response = await client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        raw: str = response.content[0].text  # type: ignore[union-attr]
        cleaned = _strip_markdown_fencing(raw)

        try:
            return DiagnosticReport.model_validate_json(cleaned)
        except (ValidationError, json.JSONDecodeError) as first_err:
            # One retry with a correction prompt including the error
            correction_response = await client.messages.create(
                model="claude-sonnet-4-5-20250929",
                max_tokens=2000,
                system=SYSTEM_PROMPT,
                messages=[
                    {"role": "user", "content": user_message},
                    {"role": "assistant", "content": raw},
                    {
                        "role": "user",
                        "content": (
                            "Your previous response was not valid JSON matching the "
                            f"DiagnosticReport schema. Error: {first_err}. "
                            "Return ONLY valid JSON with no markdown or preamble."
                        ),
                    },
                ],
            )
            corrected = _strip_markdown_fencing(
                correction_response.content[0].text  # type: ignore[union-attr]
            )
            return DiagnosticReport.model_validate_json(corrected)

    except anthropic.APIError:
        return _build_fallback_report(diagnostic_data)


# ---------------------------------------------------------------------------
# Deterministic fallback (no LLM call)
# ---------------------------------------------------------------------------


def _build_fallback_report(diagnostic_data: dict[str, Any]) -> DiagnosticReport:
    """Produce a deterministic DiagnosticReport when the LLM API is unavailable.

    Scans the assembled diagnostic payload for known bad signals and applies
    score deductions matching the severity rules in the system prompt.
    """
    findings: list[Finding] = []
    score = 100

    auth: dict[str, Any] = diagnostic_data.get("authentication", {})
    blacklists: dict[str, Any] = diagnostic_data.get("blacklists", {})
    spam_data: dict[str, Any] = diagnostic_data.get("spam_analysis", {})

    # ---- SPF ----
    spf: dict[str, Any] = auth.get("spf", {})
    spf_status: str = spf.get("status", "missing")
    if spf_status == "fail":
        findings.append(
            Finding(
                area="SPF",
                severity="CRITICAL",
                finding="SPF authentication is failing",
                impact="Emails may be rejected by receiving mail servers",
                recommendation=(
                    "Review and fix your SPF record to ensure it covers all sending IPs"
                ),
                technical_details=f"SPF record: {spf.get('record') or 'none'}",
            )
        )
        score -= 25
    elif spf_status == "missing":
        findings.append(
            Finding(
                area="SPF",
                severity="HIGH",
                finding="No SPF record found",
                impact="Emails are at higher risk of being marked as spam",
                recommendation=(
                    "Add an SPF record to your DNS to authorize your sending mail servers"
                ),
                technical_details="No SPF TXT record found in DNS",
            )
        )
        score -= 20

    # ---- DKIM ----
    dkim: dict[str, Any] = auth.get("dkim", {})
    dkim_status: str = dkim.get("status", "missing")
    if dkim_status == "missing":
        findings.append(
            Finding(
                area="DKIM",
                severity="HIGH",
                finding="DKIM is not configured",
                impact="Emails lack cryptographic signing, reducing deliverability",
                recommendation=(
                    "Configure DKIM signing for your domain and publish the public key in DNS"
                ),
                technical_details="No DKIM selectors found in DNS",
            )
        )
        score -= 20

    # ---- DMARC ----
    dmarc_auth: dict[str, Any] = auth.get("dmarc", {})
    dmarc_status: str = dmarc_auth.get("status", "missing")
    dmarc_policy: str | None = dmarc_auth.get("policy")
    if dmarc_status == "missing":
        findings.append(
            Finding(
                area="DMARC",
                severity="HIGH",
                finding="No DMARC record found",
                impact="No policy to handle emails that fail SPF/DKIM checks",
                recommendation=("Add a DMARC record starting with p=none to begin monitoring"),
                technical_details="No DMARC TXT record found at _dmarc subdomain",
            )
        )
        score -= 15
    elif dmarc_policy == "none":
        findings.append(
            Finding(
                area="DMARC",
                severity="HIGH",
                finding="DMARC policy is set to 'none' (monitor only)",
                impact="Unauthorized senders using your domain face no enforcement action",
                recommendation=(
                    "Progress DMARC policy to 'quarantine' then 'reject' after analyzing reports"
                ),
                technical_details=f"DMARC record: {dmarc_auth.get('record') or 'none'}",
            )
        )
        score -= 15

    # ---- Blacklists ----
    listed_on: list[dict[str, Any]] = blacklists.get("listed_on", [])
    listed_count = len(listed_on)
    list_names = ", ".join(str(li.get("list", "")) for li in listed_on)
    if listed_count >= 3:
        findings.append(
            Finding(
                area="Blacklist",
                severity="CRITICAL",
                finding=f"IP or domain listed on {listed_count} blacklists",
                impact="Emails are being blocked or rejected by many mail servers",
                recommendation=(
                    "Investigate the source of spam/abuse and request delisting from each DNSBL"
                ),
                technical_details=f"Listed on: {list_names}",
            )
        )
        score -= 30
    elif listed_count >= 1:
        findings.append(
            Finding(
                area="Blacklist",
                severity="HIGH",
                finding=f"IP or domain listed on {listed_count} blacklist(s)",
                impact="Some mail servers may reject or filter your emails",
                recommendation="Request delisting from each DNSBL listed",
                technical_details=f"Listed on: {list_names}",
            )
        )
        score -= 20

    # ---- SpamAssassin ----
    spam_score: float | None = spam_data.get("spamassassin_score")
    if spam_score is not None:
        threshold: float = spam_data.get("threshold", 5.0)
        if spam_score > 5.0:
            findings.append(
                Finding(
                    area="Content",
                    severity="CRITICAL",
                    finding=f"SpamAssassin score {spam_score} exceeds spam threshold",
                    impact="Emails will be classified as spam by SpamAssassin-based filters",
                    recommendation=("Review email content and eliminate spam-triggering elements"),
                    technical_details=f"Score: {spam_score}, Threshold: {threshold}",
                )
            )
            score -= 25
        elif spam_score >= 2.0:
            findings.append(
                Finding(
                    area="Content",
                    severity="MEDIUM",
                    finding=f"SpamAssassin score {spam_score} is elevated",
                    impact="Some spam filters may flag your emails",
                    recommendation=(
                        "Reduce spam triggers in email content and strengthen authentication"
                    ),
                    technical_details=f"Score: {spam_score}, Threshold: {threshold}",
                )
            )
            score -= 10

    score = max(0, min(100, score))

    # Top 3 priority actions from critical → high findings
    ordered = [f for f in findings if f.severity == "CRITICAL"] + [
        f for f in findings if f.severity == "HIGH"
    ]
    priority_actions: list[str] = [f.recommendation for f in ordered[:3]]
    if not priority_actions:
        priority_actions = [
            "Continue monitoring your email authentication and deliverability metrics"
        ]

    summary = (
        f"Email deliverability health score: {score}/100. "
        f"Found {len(findings)} issue(s) requiring attention."
        if findings
        else f"Email deliverability health score: {score}/100. No major issues detected."
    )

    return DiagnosticReport(
        overall_health_score=score,
        summary=summary,
        findings=findings,
        priority_actions=priority_actions[:3],
    )
