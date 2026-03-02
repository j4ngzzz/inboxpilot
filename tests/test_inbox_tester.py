"""Tests for app/services/inbox_tester.py.

Strategy:
  - SES: moto @mock_aws for integration tests; unittest.mock patch for MIME
    structure inspection (moto does not expose raw sent-message bytes via the
    public API).
  - IMAP: patch app.services.inbox_tester.imaplib entirely; configure
    IMAP4_SSL instances per test scenario.
  - time.sleep / time.monotonic: patched to skip real delays and control
    timeout progression.
"""

from __future__ import annotations

import email as email_lib
import os
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws

from app.schemas.inbox_placement import SeedAccount, SeedResult
from app.services.inbox_tester import (
    _poll_single_seed,
    aggregate_results,
    poll_seed_accounts,
    send_test_email,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# Stable fake AWS credentials for moto (must be set before any boto3 call).
_AWS_ENV = {
    "AWS_ACCESS_KEY_ID": "testing",
    "AWS_SECRET_ACCESS_KEY": "testing",
    "AWS_DEFAULT_REGION": "us-east-1",
    "AWS_SECURITY_TOKEN": "testing",
    "AWS_SESSION_TOKEN": "testing",
}


def _seed(
    email: str = "seed@gmail.com",
    provider: str = "gmail",
    imap_host: str = "imap.gmail.com",
    imap_port: int = 993,
    inbox_folder: str = "INBOX",
    spam_folder: str = "[Gmail]/Spam",
) -> SeedAccount:
    return SeedAccount(
        email=email,
        password="password",
        provider=provider,
        imap_host=imap_host,
        imap_port=imap_port,
        inbox_folder=inbox_folder,
        spam_folder=spam_folder,
    )


def _make_imap_conn(
    inbox_ids: list[bytes] | None = None,
    spam_ids: list[bytes] | None = None,
    search_exc: Exception | None = None,
) -> MagicMock:
    """Build a mock IMAP4_SSL connection.

    inbox_ids / spam_ids: message-ID bytes returned for that folder.
    search_exc: if set, conn.search() raises this exception instead.
    """
    _inbox = inbox_ids or []
    _spam = spam_ids or []

    conn = MagicMock()
    conn.login.return_value = ("OK", [b"Logged in"])
    conn.logout.return_value = ("BYE", [b"Logout"])

    # Track the currently selected folder across select() calls.
    _selected: list[str] = [""]

    def _select(folder: str) -> tuple[str, list[bytes]]:
        _selected[0] = folder
        return ("OK", [b"1"])

    def _search(charset: None, criterion: str, value: str) -> tuple[str, list[bytes]]:
        if search_exc is not None:
            raise search_exc
        ids = b" ".join(_inbox) if _selected[0] == "INBOX" else b" ".join(_spam)
        return ("OK", [ids])

    conn.select.side_effect = _select
    conn.search.side_effect = _search
    return conn


# ---------------------------------------------------------------------------
# send_test_email — SES integration (moto)
# ---------------------------------------------------------------------------


@mock_aws
def test_send_test_email_returns_ids() -> None:
    with patch.dict(os.environ, _AWS_ENV):
        ses = boto3.client("ses", region_name="us-east-1")
        ses.verify_email_identity(EmailAddress="from@example.com")

        result = send_test_email(
            from_addr="from@example.com",
            to_addrs=["seed@gmail.com"],
            subject="Test",
            html_body="<p>Hello</p>",
            text_body="Hello",
            region="us-east-1",
        )

    assert result["test_id"].startswith("ipt-")
    assert len(result["test_id"]) == len("ipt-") + 12
    assert result["message_id"]  # non-empty string from moto


@mock_aws
def test_send_test_email_calls_ses() -> None:
    """SES send_raw_email is invoked with correct Source/Destinations."""
    with patch.dict(os.environ, _AWS_ENV):
        ses = boto3.client("ses", region_name="us-east-1")
        ses.verify_email_identity(EmailAddress="sender@example.com")

        # Wrap boto3 so we can inspect the call without losing moto interception.
        with patch("app.services.inbox_tester.boto3", wraps=boto3) as mock_b3:
            mock_client = MagicMock(wraps=ses)
            mock_b3.client.return_value = mock_client

            send_test_email(
                from_addr="sender@example.com",
                to_addrs=["a@gmail.com", "b@outlook.com"],
                subject="Placement",
                html_body="<p>Hi</p>",
                text_body="Hi",
                region="us-east-1",
            )

        mock_client.send_raw_email.assert_called_once()
        call_kwargs = mock_client.send_raw_email.call_args.kwargs
        assert call_kwargs["Source"] == "sender@example.com"
        assert "a@gmail.com" in call_kwargs["Destinations"]
        assert "b@outlook.com" in call_kwargs["Destinations"]


# ---------------------------------------------------------------------------
# send_test_email — MIME structure (boto3 patched to capture raw bytes)
# ---------------------------------------------------------------------------


@patch("app.services.inbox_tester.boto3")
def test_send_test_email_builds_mime(mock_boto3: MagicMock) -> None:
    """Email must have both text/plain and text/html parts, plus required headers."""
    mock_client = MagicMock()
    mock_boto3.client.return_value = mock_client
    mock_client.send_raw_email.return_value = {"MessageId": "msg-id-123"}

    result = send_test_email(
        from_addr="from@example.com",
        to_addrs=["seed@gmail.com"],
        subject="Deliverability Test",
        html_body="<p>Hello world</p>",
        text_body="Hello world",
        region="us-east-1",
    )

    raw_data: bytes = mock_client.send_raw_email.call_args.kwargs["RawMessage"]["Data"]
    msg = email_lib.message_from_bytes(raw_data)

    # Multipart/alternative with both parts.
    assert msg.is_multipart()
    parts = msg.get_payload()
    assert isinstance(parts, list)
    content_types = [p.get_content_type() for p in parts]  # type: ignore[union-attr]
    assert "text/plain" in content_types
    assert "text/html" in content_types

    # test_id embedded in Subject and as a dedicated header.
    test_id = result["test_id"]
    assert test_id in msg["Subject"]
    assert msg["X-Test-ID"] == test_id

    # List-Unsubscribe present.
    assert msg["List-Unsubscribe"] is not None
    assert "unsubscribe@example.com" in msg["List-Unsubscribe"]


# ---------------------------------------------------------------------------
# _poll_single_seed — IMAP scenarios
# ---------------------------------------------------------------------------


@patch("app.services.inbox_tester.time.sleep")
@patch("app.services.inbox_tester.time.monotonic")
@patch("app.services.inbox_tester.imaplib")
def test_poll_finds_in_inbox(
    mock_imaplib: MagicMock,
    mock_mono: MagicMock,
    mock_sleep: MagicMock,
) -> None:
    """Message found in INBOX → placement='inbox'."""
    # start=0.0, loop-check=5.0, elapsed=10.0
    mock_mono.side_effect = [0.0, 5.0, 10.0]
    mock_imaplib.IMAP4_SSL.return_value = _make_imap_conn(inbox_ids=[b"1"])

    result = _poll_single_seed(
        seed_email="seed@gmail.com",
        password="pass",
        provider="gmail",
        imap_host="imap.gmail.com",
        imap_port=993,
        inbox_folder="INBOX",
        spam_folder="[Gmail]/Spam",
        test_id="ipt-abc123456789",
        timeout=300,
        interval=15,
    )

    assert result.placement == "inbox"
    assert result.folder == "INBOX"
    assert result.latency_seconds == 10.0
    assert result.provider == "gmail"


@patch("app.services.inbox_tester.time.sleep")
@patch("app.services.inbox_tester.time.monotonic")
@patch("app.services.inbox_tester.imaplib")
def test_poll_finds_in_spam(
    mock_imaplib: MagicMock,
    mock_mono: MagicMock,
    mock_sleep: MagicMock,
) -> None:
    """Message absent from inbox but found in spam → placement='spam'."""
    mock_mono.side_effect = [0.0, 5.0, 10.0]
    mock_imaplib.IMAP4_SSL.return_value = _make_imap_conn(inbox_ids=[], spam_ids=[b"1"])

    result = _poll_single_seed(
        seed_email="seed@gmail.com",
        password="pass",
        provider="gmail",
        imap_host="imap.gmail.com",
        imap_port=993,
        inbox_folder="INBOX",
        spam_folder="[Gmail]/Spam",
        test_id="ipt-abc123456789",
        timeout=300,
        interval=15,
    )

    assert result.placement == "spam"
    assert result.folder == "[Gmail]/Spam"
    assert result.latency_seconds == 10.0


@patch("app.services.inbox_tester.time.sleep")
@patch("app.services.inbox_tester.time.monotonic")
@patch("app.services.inbox_tester.imaplib")
def test_poll_timeout_returns_missing(
    mock_imaplib: MagicMock,
    mock_mono: MagicMock,
    mock_sleep: MagicMock,
) -> None:
    """When timeout elapses before finding the message → placement='missing'."""
    # start=0.0, loop-check immediately exceeds timeout=60
    mock_mono.side_effect = [0.0, 400.0]
    mock_imaplib.IMAP4_SSL.return_value = _make_imap_conn()

    result = _poll_single_seed(
        seed_email="seed@gmail.com",
        password="pass",
        provider="gmail",
        imap_host="imap.gmail.com",
        imap_port=993,
        inbox_folder="INBOX",
        spam_folder="[Gmail]/Spam",
        test_id="ipt-abc123456789",
        timeout=60,
        interval=15,
    )

    assert result.placement == "missing"
    assert result.folder is None
    assert result.latency_seconds is None


@patch("app.services.inbox_tester.time.sleep")
@patch("app.services.inbox_tester.time.monotonic")
@patch("app.services.inbox_tester.imaplib")
def test_poll_imap_logout_called_on_search_error(
    mock_imaplib: MagicMock,
    mock_mono: MagicMock,
    mock_sleep: MagicMock,
) -> None:
    """conn.logout() must be called in the finally block even when search raises."""
    mock_mono.side_effect = [0.0, 5.0]
    conn = _make_imap_conn(search_exc=OSError("IMAP connection reset"))
    mock_imaplib.IMAP4_SSL.return_value = conn

    with pytest.raises(OSError, match="IMAP connection reset"):
        _poll_single_seed(
            seed_email="seed@gmail.com",
            password="pass",
            provider="gmail",
            imap_host="imap.gmail.com",
            imap_port=993,
            inbox_folder="INBOX",
            spam_folder="[Gmail]/Spam",
            test_id="ipt-abc123456789",
            timeout=300,
            interval=15,
        )

    conn.logout.assert_called_once()


# ---------------------------------------------------------------------------
# poll_seed_accounts — concurrent execution
# ---------------------------------------------------------------------------


@patch("app.services.inbox_tester.time.sleep")
@patch("app.services.inbox_tester.time.monotonic")
@patch("app.services.inbox_tester.imaplib")
def test_poll_concurrent_execution(
    mock_imaplib: MagicMock,
    mock_mono: MagicMock,
    mock_sleep: MagicMock,
) -> None:
    """poll_seed_accounts with 3 seeds returns 3 results, all concurrently."""
    # Always return 0.0 so the while condition is always True on first check
    # and elapsed is 0.0 — each thread finds a message immediately.
    mock_mono.return_value = 0.0

    # Use side_effect (factory) so each thread gets its own conn instance.
    mock_imaplib.IMAP4_SSL.side_effect = lambda host, port: _make_imap_conn(inbox_ids=[b"1"])

    seeds = [_seed(email=f"seed{i}@gmail.com") for i in range(3)]

    results = poll_seed_accounts(
        seeds=seeds,
        test_id="ipt-concurrent123",
        timeout=300,
        interval=15,
        initial_delay=0,
    )

    assert len(results) == 3
    assert all(r.placement == "inbox" for r in results)
    assert all(r.provider == "gmail" for r in results)


@patch("app.services.inbox_tester.time.sleep")
def test_poll_empty_seeds_returns_empty(mock_sleep: MagicMock) -> None:
    """poll_seed_accounts with no seeds short-circuits without sleeping."""
    results = poll_seed_accounts(
        seeds=[],
        test_id="ipt-empty",
        timeout=300,
        interval=15,
        initial_delay=30,
    )
    assert results == []
    mock_sleep.assert_not_called()


# ---------------------------------------------------------------------------
# aggregate_results
# ---------------------------------------------------------------------------


def test_aggregate_results_rates() -> None:
    """2 inbox + 1 spam + 1 missing → correct counts and rates."""
    results = [
        SeedResult(
            seed_email="a@gmail.com",
            provider="gmail",
            placement="inbox",
            folder="INBOX",
            latency_seconds=10.0,
        ),
        SeedResult(
            seed_email="b@outlook.com",
            provider="outlook",
            placement="inbox",
            folder="INBOX",
            latency_seconds=15.0,
        ),
        SeedResult(
            seed_email="c@yahoo.com",
            provider="yahoo",
            placement="spam",
            folder="Bulk Mail",
            latency_seconds=20.0,
        ),
        SeedResult(
            seed_email="d@aol.com",
            provider="aol",
            placement="missing",
            folder=None,
            latency_seconds=None,
        ),
    ]

    resp = aggregate_results("ipt-test123456", results)

    assert resp.test_id == "ipt-test123456"
    assert resp.total_seeds == 4
    assert resp.inbox_count == 2
    assert resp.spam_count == 1
    assert resp.missing_count == 1
    assert resp.inbox_rate == 0.5
    assert resp.spam_rate == 0.25
    assert resp.status == "completed"
    assert len(resp.results) == 4


def test_aggregate_zero_seeds() -> None:
    """Empty results list produces zero rates without a ZeroDivisionError."""
    resp = aggregate_results("ipt-empty123456", [])

    assert resp.total_seeds == 0
    assert resp.inbox_count == 0
    assert resp.spam_count == 0
    assert resp.missing_count == 0
    assert resp.inbox_rate == 0.0
    assert resp.spam_rate == 0.0
    assert resp.status == "no_seeds"
