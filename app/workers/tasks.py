"""Celery tasks for InboxPilot."""

from __future__ import annotations

from typing import Any

from botocore.exceptions import ClientError

from app.config import Settings, get_settings
from app.schemas.inbox_placement import SeedAccount
from app.services.inbox_tester import (
    PROVIDER_FOLDERS,
    aggregate_results,
    poll_seed_accounts,
    send_test_email,
)
from app.workers.celery_app import celery_app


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
