"""Inbox placement testing service.

Sends a test email via AWS SES to seed accounts, then polls each account via
IMAP to detect whether the email landed in inbox, spam, or went missing.
"""

from __future__ import annotations

import imaplib
import time
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import TypedDict

import boto3

from app.schemas.inbox_placement import InboxTestResponse, SeedAccount, SeedResult

# IMAP server info per provider.
PROVIDER_FOLDERS: dict[str, dict[str, str | int]] = {
    "gmail": {
        "host": "imap.gmail.com",
        "port": 993,
        "inbox": "INBOX",
        "spam": "[Gmail]/Spam",
    },
    "outlook": {
        "host": "outlook.office365.com",
        "port": 993,
        "inbox": "INBOX",
        "spam": "Junk",
    },
    "yahoo": {
        "host": "imap.mail.yahoo.com",
        "port": 993,
        "inbox": "INBOX",
        "spam": "Bulk Mail",
    },
    "aol": {
        "host": "imap.aol.com",
        "port": 993,
        "inbox": "INBOX",
        "spam": "Bulk Mail",
    },
}

# Gmail enforces a 15 concurrent IMAP connection limit per account.
_IMAP_MAX_WORKERS = 15


class SendResult(TypedDict):
    test_id: str
    message_id: str


def send_test_email(
    from_addr: str,
    to_addrs: list[str],
    subject: str,
    html_body: str,
    text_body: str,
    region: str = "us-east-1",
) -> SendResult:
    """Send a test email via SES and return the test_id and SES message_id.

    Uses send_raw_email so we can inject custom headers (X-Test-ID,
    List-Unsubscribe). The test_id is also embedded in the Subject line
    because IMAP header search is unreliable across providers.
    """
    test_id = f"ipt-{uuid.uuid4().hex[:12]}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"{subject} [{test_id}]"
    msg["From"] = from_addr
    msg["To"] = ", ".join(to_addrs)
    msg["X-Test-ID"] = test_id

    # List-Unsubscribe reduces penalty from aggressive spam filters.
    sender_domain = from_addr.split("@")[-1]
    msg["List-Unsubscribe"] = f"<mailto:unsubscribe@{sender_domain}>"

    # Attach plain text first, then HTML (RFC 2046: last MIME part is preferred
    # for display, so HTML comes second to maximize rendering chances).
    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    client = boto3.client("ses", region_name=region)
    response = client.send_raw_email(
        Source=from_addr,
        Destinations=to_addrs,
        RawMessage={"Data": msg.as_bytes()},
    )

    return SendResult(test_id=test_id, message_id=response["MessageId"])


def _poll_single_seed(
    seed_email: str,
    password: str,
    provider: str,
    imap_host: str,
    imap_port: int,
    inbox_folder: str,
    spam_folder: str,
    test_id: str,
    timeout: int,
    interval: int,
) -> SeedResult:
    """Poll one IMAP account until the test email is found or the timeout expires.

    Opens a *new* IMAP connection on every poll iteration to respect Gmail's
    15-concurrent-connection limit and to simplify session management.
    The finally block ensures logout is always called even on errors.
    """
    start = time.monotonic()

    while time.monotonic() - start < timeout:
        conn: imaplib.IMAP4_SSL | None = None
        try:
            conn = imaplib.IMAP4_SSL(imap_host, imap_port)
            conn.login(seed_email, password)

            # Check inbox folder first.
            conn.select(inbox_folder)
            _, inbox_data = conn.search(None, "SUBJECT", f'"{test_id}"')
            if inbox_data[0]:
                elapsed = time.monotonic() - start
                return SeedResult(
                    seed_email=seed_email,
                    provider=provider,
                    placement="inbox",
                    folder=inbox_folder,
                    latency_seconds=round(elapsed, 2),
                )

            # Check spam / junk folder.
            conn.select(spam_folder)
            _, spam_data = conn.search(None, "SUBJECT", f'"{test_id}"')
            if spam_data[0]:
                elapsed = time.monotonic() - start
                return SeedResult(
                    seed_email=seed_email,
                    provider=provider,
                    placement="spam",
                    folder=spam_folder,
                    latency_seconds=round(elapsed, 2),
                )
        finally:
            if conn is not None:
                conn.logout()

        time.sleep(interval)

    return SeedResult(
        seed_email=seed_email,
        provider=provider,
        placement="missing",
        folder=None,
        latency_seconds=None,
    )


def poll_seed_accounts(
    seeds: list[SeedAccount],
    test_id: str,
    timeout: int = 300,
    interval: int = 15,
    initial_delay: int = 30,
) -> list[SeedResult]:
    """Wait for delivery, then poll all seed accounts concurrently.

    Caps parallelism at _IMAP_MAX_WORKERS (15) to respect Gmail's connection limit.
    """
    if not seeds:
        return []

    time.sleep(initial_delay)

    max_workers = min(len(seeds), _IMAP_MAX_WORKERS)
    future_list: list[Future[SeedResult]] = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for seed in seeds:
            future_list.append(
                executor.submit(
                    _poll_single_seed,
                    seed_email=seed.email,
                    password=seed.password,
                    provider=seed.provider,
                    imap_host=seed.imap_host,
                    imap_port=seed.imap_port,
                    inbox_folder=seed.inbox_folder,
                    spam_folder=seed.spam_folder,
                    test_id=test_id,
                    timeout=timeout,
                    interval=interval,
                )
            )

    # All futures are complete after the executor context exits.
    return [f.result() for f in future_list]


def aggregate_results(test_id: str, results: list[SeedResult]) -> InboxTestResponse:
    """Aggregate per-seed results into a summary response."""
    total = len(results)
    inbox_count = sum(1 for r in results if r.placement == "inbox")
    spam_count = sum(1 for r in results if r.placement == "spam")
    missing_count = sum(1 for r in results if r.placement == "missing")

    inbox_rate = inbox_count / total if total > 0 else 0.0
    spam_rate = spam_count / total if total > 0 else 0.0
    status = "completed" if total > 0 else "no_seeds"

    return InboxTestResponse(
        test_id=test_id,
        status=status,
        total_seeds=total,
        inbox_count=inbox_count,
        spam_count=spam_count,
        missing_count=missing_count,
        inbox_rate=round(inbox_rate, 4),
        spam_rate=round(spam_rate, 4),
        results=results,
    )
