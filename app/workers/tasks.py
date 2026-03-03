"""Celery tasks for InboxPilot."""

from __future__ import annotations

import base64
import uuid
from typing import Any

from botocore.exceptions import ClientError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlmodel import select

from app.config import Settings, get_settings
from app.models.blacklist_check import BlacklistCheck
from app.models.dns_check import DnsCheck
from app.models.domain import Domain
from app.models.health_score import HealthScore
from app.schemas.diagnostics import DiagnosticReport
from app.schemas.dns import DnsCheckRequest
from app.schemas.inbox_placement import SeedAccount
from app.services.blacklist_checker import (
    DomainBlacklistResult,
    IpBlacklistResult,
    check_domain_blacklists,
    check_ip_blacklists,
)
from app.services.dns_checker import check_domain
from app.services.inbox_tester import (
    PROVIDER_FOLDERS,
    aggregate_results,
    poll_seed_accounts,
    send_test_email,
)
from app.services.llm_analyzer import analyze_diagnostic, assemble_diagnostic_payload
from app.services.spam_scorer import SpamResult, check_spam_score
from app.workers.celery_app import celery_app
from app.workers.helpers import get_worker_session_factory, publish_progress, run_async


def _build_default_seeds(settings: Settings) -> list[SeedAccount]:
    """Build seed account list from configured environment variables.

    Skips any provider whose email is empty (not configured).
    """
    candidates: list[tuple[str, str, str]] = [
        (settings.GMAIL_SEED_1_EMAIL, settings.GMAIL_SEED_1_PASSWORD, "gmail"),
        (settings.OUTLOOK_SEED_1_EMAIL, settings.OUTLOOK_SEED_1_PASSWORD, "outlook"),
        (settings.YAHOO_SEED_1_EMAIL, settings.YAHOO_SEED_1_PASSWORD, "yahoo"),
        (settings.AOL_SEED_1_EMAIL, settings.AOL_SEED_1_PASSWORD, "aol"),
    ]
    seeds: list[SeedAccount] = []
    for email, password, provider in candidates:
        if not email:
            continue
        folders = PROVIDER_FOLDERS[provider]
        seeds.append(
            SeedAccount(
                email=email,
                password=password,
                provider=provider,
                imap_host=str(folders["host"]),
                imap_port=int(folders["port"]),  # type: ignore[arg-type]
                inbox_folder=str(folders["inbox"]),
                spam_folder=str(folders["spam"]),
            )
        )
    return seeds


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def run_inbox_placement_test(
    self: Any,
    from_address: str,
    subject: str,
    html_body: str,
    text_body: str,
    seed_accounts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Orchestrate a full inbox placement test.

    1. Build seed account list (from args or config defaults).
    2. Send test email via SES — retry on ClientError with exponential backoff.
    3. Poll each seed account via IMAP.
    4. Aggregate and return results as a JSON-serializable dict.
    """
    settings = get_settings()

    seeds: list[SeedAccount] = (
        [SeedAccount(**s) for s in seed_accounts]
        if seed_accounts
        else _build_default_seeds(settings)
    )
    to_addrs = [s.email for s in seeds]

    try:
        send_result = send_test_email(
            from_addr=from_address,
            to_addrs=to_addrs,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            region=settings.AWS_REGION,
        )
    except ClientError as exc:
        # Exponential backoff: 60s, 120s, 240s for retries 0–2.
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)

    test_id = send_result["test_id"]

    results = poll_seed_accounts(
        seeds=seeds,
        test_id=test_id,
        timeout=settings.IMAP_POLL_TIMEOUT,
        interval=settings.IMAP_POLL_INTERVAL,
        initial_delay=settings.IMAP_INITIAL_DELAY,
    )

    response = aggregate_results(test_id=test_id, results=results)
    return response.model_dump()


# ---------------------------------------------------------------------------
# Full diagnostic orchestration — DB helpers
# ---------------------------------------------------------------------------


async def _load_domain(
    session_factory: async_sessionmaker[AsyncSession],
    domain_id: uuid.UUID,
) -> Domain:
    """Load a Domain record by UUID. Raises ValueError if not found."""
    async with session_factory() as session:
        stmt = select(Domain).where(Domain.id == domain_id)
        result = await session.execute(stmt)
        domain = result.scalars().first()
        if domain is None:
            msg = f"Domain {domain_id} not found"
            raise ValueError(msg)
        return domain


async def _persist_dns_check(
    session_factory: async_sessionmaker[AsyncSession],
    domain_id: uuid.UUID,
    dns_result: Any,
) -> None:
    """Insert a DnsCheck row from the DNS checker response."""
    async with session_factory() as session:
        dns_check = DnsCheck(
            domain_id=domain_id,
            spf_record=dns_result.spf.record,
            spf_valid=dns_result.spf.valid,
            spf_dns_lookups=dns_result.spf.dns_lookups,
            spf_warnings=dns_result.spf.warnings,
            dkim_records=dns_result.dkim.records,
            dkim_valid=dns_result.dkim.valid,
            dmarc_record=dns_result.dmarc.record,
            dmarc_valid=dns_result.dmarc.valid,
            dmarc_policy=dns_result.dmarc.policy,
            dmarc_subdomain_policy=dns_result.dmarc.subdomain_policy,
            dmarc_pct=dns_result.dmarc.pct,
            dmarc_rua=dns_result.dmarc.rua,
            mx_hosts=[h.model_dump() for h in dns_result.mx_hosts],
            has_starttls=dns_result.has_starttls,
            reverse_dns_valid=dns_result.reverse_dns_valid,
            dnssec_enabled=dns_result.dnssec_enabled,
        )
        session.add(dns_check)
        await session.commit()


async def _persist_blacklist_check(
    session_factory: async_sessionmaker[AsyncSession],
    domain_id: uuid.UUID,
    ip_address: str,
    result: IpBlacklistResult | DomainBlacklistResult,
) -> None:
    """Insert a BlacklistCheck row from a blacklist result."""
    async with session_factory() as session:
        check = BlacklistCheck(
            domain_id=domain_id,
            ip_address=ip_address,
            total_lists_checked=result.total_lists_checked,
            listed_count=result.listed_count,
            listings=[li.model_dump() for li in result.listings],
            clean=result.clean,
        )
        session.add(check)
        await session.commit()


async def _persist_health_score(
    session_factory: async_sessionmaker[AsyncSession],
    domain_id: uuid.UUID,
    overall_score: int,
    spf_score: int,
    dkim_score: int,
    dmarc_score: int,
    blacklist_score: int,
    inbox_placement_score: int | None,
    spam_score_val: float | None,
    factors: dict[str, Any],
) -> None:
    """Insert a HealthScore row."""
    async with session_factory() as session:
        hs = HealthScore(
            domain_id=domain_id,
            overall_score=overall_score,
            spf_score=spf_score,
            dkim_score=dkim_score,
            dmarc_score=dmarc_score,
            blacklist_score=blacklist_score,
            inbox_placement_score=inbox_placement_score,
            spam_score=spam_score_val,
            factors=factors,
        )
        session.add(hs)
        await session.commit()


# ---------------------------------------------------------------------------
# Health score computation from findings (severity-based deduction)
# ---------------------------------------------------------------------------

_SEVERITY_DEDUCTIONS: dict[str, int] = {
    "CRITICAL": 30,
    "HIGH": 20,
    "MEDIUM": 10,
    "LOW": 5,
}


def _compute_health_score(report: DiagnosticReport) -> int:
    """Compute health score: start at 100, deduct per finding severity.

    CRITICAL=-30, HIGH=-20, MEDIUM=-10, LOW=-5.
    """
    score = 100
    for finding in report.findings:
        score -= _SEVERITY_DEDUCTIONS.get(finding.severity, 0)
    return max(0, min(100, score))


# ---------------------------------------------------------------------------
# Full diagnostic orchestration task
# ---------------------------------------------------------------------------


def _run_diagnostic_impl(
    task_id: str,
    retries: int,
    domain_id: str,
    include_inbox_test: bool = False,
    include_spam_check: bool = False,
    from_address: str | None = None,
    subject: str | None = None,
    html_body: str | None = None,
    text_body: str | None = None,
    email_content_base64: str | None = None,
) -> dict[str, Any]:
    """Core diagnostic logic, separated from Celery task for testability.

    Steps: DNS → Blacklist → Inbox Placement (opt) → Spam Scoring (opt)
    → LLM Analysis → Health Score computation → persist and return.

    Each step is independently try/excepted so one failure doesn't block others.
    Progress is published to Redis channel ``diagnostic:{task_id}`` at each step.

    Raises on unrecoverable errors (e.g. domain not found) so the caller
    (Celery task) can decide whether to retry.
    """
    settings = get_settings()
    redis_url = settings.REDIS_URL
    session_factory = get_worker_session_factory()

    def _publish(
        step: str, status: str, progress: int, detail: str | None = None, error: str | None = None
    ) -> None:
        publish_progress(redis_url, task_id, step, status, progress, detail, error)

    _publish("started", "started", 0, detail="Diagnostic run starting")

    # ---- Load domain ----
    domain_uuid = uuid.UUID(domain_id)
    domain = run_async(_load_domain(session_factory, domain_uuid))
    domain_name: str = domain.domain
    sending_ips: list[str] = domain.sending_ips if domain.sending_ips else []
    dkim_selectors: list[str] = (
        domain.dkim_selectors if domain.dkim_selectors else ["google", "selector1", "selector2"]
    )

    # ---- Step 1: DNS Check ----
    dns_result = None
    _publish("dns_check", "in_progress", 10, detail="Running DNS checks")
    try:
        req = DnsCheckRequest(domain=domain_name, dkim_selectors=dkim_selectors)
        dns_result = check_domain(req)
        run_async(_persist_dns_check(session_factory, domain_uuid, dns_result))
        _publish("dns_check", "completed", 20, detail="DNS checks complete")
    except Exception as exc:
        _publish("dns_check", "failed", 20, error=str(exc))

    # ---- Step 2: Blacklist Check ----
    ip_blacklist_results: list[IpBlacklistResult] = []
    domain_bl_result: DomainBlacklistResult | None = None
    _publish("blacklist_check", "in_progress", 25, detail="Checking blacklists")
    try:
        for ip in sending_ips:
            ip_result: IpBlacklistResult = run_async(check_ip_blacklists(ip))
            ip_blacklist_results.append(ip_result)
            run_async(_persist_blacklist_check(session_factory, domain_uuid, ip, ip_result))

        domain_bl_result = run_async(check_domain_blacklists(domain_name))
        run_async(
            _persist_blacklist_check(session_factory, domain_uuid, domain_name, domain_bl_result)
        )
        _publish("blacklist_check", "completed", 40, detail="Blacklist checks complete")
    except Exception as exc:
        _publish("blacklist_check", "failed", 40, error=str(exc))

    # Pick worst IP result for LLM payload
    worst_ip_bl: IpBlacklistResult | None = None
    if ip_blacklist_results:
        worst_ip_bl = max(ip_blacklist_results, key=lambda r: r.listed_count)

    # ---- Step 3: Inbox Placement (optional) ----
    inbox_result = None
    if include_inbox_test and from_address:
        _publish("inbox_placement", "in_progress", 45, detail="Running inbox placement test")
        try:
            seeds = _build_default_seeds(settings)
            to_addrs = [s.email for s in seeds]
            send_result = send_test_email(
                from_addr=from_address,
                to_addrs=to_addrs,
                subject=subject or "InboxPilot Diagnostic Test",
                html_body=html_body or "<p>Diagnostic test email</p>",
                text_body=text_body or "Diagnostic test email",
                region=settings.AWS_REGION,
            )
            test_id = send_result["test_id"]
            results = poll_seed_accounts(
                seeds=seeds,
                test_id=test_id,
                timeout=settings.IMAP_POLL_TIMEOUT,
                interval=settings.IMAP_POLL_INTERVAL,
                initial_delay=settings.IMAP_INITIAL_DELAY,
            )
            inbox_result = aggregate_results(test_id=test_id, results=results)
            _publish("inbox_placement", "completed", 55, detail="Inbox placement test complete")
        except Exception as exc:
            _publish("inbox_placement", "failed", 55, error=str(exc))

    # ---- Step 4: Spam Scoring (optional) ----
    spam_result: SpamResult | None = None
    if include_spam_check and email_content_base64:
        _publish("spam_scoring", "in_progress", 60, detail="Running spam analysis")
        try:
            email_bytes = base64.b64decode(email_content_base64)
            spam_result = run_async(check_spam_score(email_bytes))
            _publish("spam_scoring", "completed", 70, detail="Spam analysis complete")
        except Exception as exc:
            _publish("spam_scoring", "failed", 70, error=str(exc))

    # ---- Step 5: LLM Analysis ----
    report: DiagnosticReport | None = None
    if dns_result is not None:
        _publish("llm_analysis", "in_progress", 75, detail="Running LLM analysis")
        try:
            payload = assemble_diagnostic_payload(
                domain=domain_name,
                sending_ips=sending_ips,
                dns=dns_result,
                blacklist_ip=worst_ip_bl,
                blacklist_domain=domain_bl_result,
                spam=spam_result,
                inbox=inbox_result,
            )
            report = run_async(analyze_diagnostic(payload))
            _publish("llm_analysis", "completed", 85, detail="LLM analysis complete")
        except Exception as exc:
            _publish("llm_analysis", "failed", 85, error=str(exc))

    # ---- Step 6: Health Score ----
    _publish("health_score", "in_progress", 90, detail="Computing health score")
    try:
        overall_score = _compute_health_score(report) if report else 0
        spf_score = dns_result.spf.score if dns_result else 0
        dkim_score = dns_result.dkim.score if dns_result else 0
        dmarc_score = dns_result.dmarc.score if dns_result else 0

        # Blacklist score: 100 - total_listings * 20
        total_listings = sum(r.listed_count for r in ip_blacklist_results)
        if domain_bl_result:
            total_listings += domain_bl_result.listed_count
        blacklist_score = max(0, 100 - total_listings * 20)

        inbox_placement_score: int | None = None
        if inbox_result is not None:
            inbox_placement_score = int(inbox_result.inbox_rate)

        spam_score_val: float | None = None
        if spam_result is not None:
            spam_score_val = spam_result["score"]

        factors: dict[str, Any] = {
            "findings_count": len(report.findings) if report else 0,
            "llm_score": report.overall_health_score if report else None,
            "total_blacklist_listings": total_listings,
        }

        run_async(
            _persist_health_score(
                session_factory,
                domain_uuid,
                overall_score,
                spf_score,
                dkim_score,
                dmarc_score,
                blacklist_score,
                inbox_placement_score,
                spam_score_val,
                factors,
            )
        )
        _publish("health_score", "completed", 95, detail="Health score computed")
    except Exception as exc:
        _publish("health_score", "failed", 95, error=str(exc))

    # ---- Done ----
    _publish("completed", "completed", 100, detail="Diagnostic run complete")

    return {
        "domain": domain_name,
        "domain_id": domain_id,
        "task_id": task_id,
        "health_score": {
            "overall": overall_score,
            "spf": spf_score,
            "dkim": dkim_score,
            "dmarc": dmarc_score,
            "blacklist": blacklist_score,
            "inbox_placement": inbox_placement_score,
            "spam": spam_score_val,
        },
        "report": report.model_dump() if report else None,
        "ip_blacklist_results": [r.model_dump() for r in ip_blacklist_results],
        "domain_blacklist_result": (domain_bl_result.model_dump() if domain_bl_result else None),
        "inbox_result": inbox_result.model_dump() if inbox_result else None,
        "spam_result": dict(spam_result) if spam_result else None,
    }


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def run_full_diagnostic(
    self: Any,
    domain_id: str,
    include_inbox_test: bool = False,
    include_spam_check: bool = False,
    from_address: str | None = None,
    subject: str | None = None,
    html_body: str | None = None,
    text_body: str | None = None,
    email_content_base64: str | None = None,
) -> dict[str, Any]:
    """Celery wrapper for full diagnostic orchestration.

    Delegates to ``_run_diagnostic_impl`` and handles retry on failure.
    """
    task_id = self.request.id or "unknown"
    try:
        return _run_diagnostic_impl(
            task_id=task_id,
            retries=self.request.retries,
            domain_id=domain_id,
            include_inbox_test=include_inbox_test,
            include_spam_check=include_spam_check,
            from_address=from_address,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
            email_content_base64=email_content_base64,
        )
    except Exception as exc:
        settings = get_settings()
        publish_progress(settings.REDIS_URL, task_id, "failed", "failed", 0, error=str(exc))
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)
