# Skill: Inbox Placement Tester

## What This Builds
`app/services/inbox_tester.py` — sends a test email via AWS SES to seed accounts at Gmail/Outlook/Yahoo/AOL, then polls each via IMAP to determine inbox vs spam vs missing placement.

## Libraries
- `boto3` — AWS SES `send_raw_email` (NOT `send_email`, we need custom headers)
- `imaplib` — stdlib, for polling seed accounts
- `email.mime` — stdlib, for constructing MIME messages
- `uuid` — for unique test IDs

## Seed Account Setup (manual, before coding)
Minimum 8 seeds: 3 Gmail, 2 Outlook, 2 Yahoo, 1 AOL.
- Gmail: create accounts, enable 2FA, generate App Passwords (Security → App Passwords → 16-char)
- Outlook: use OAuth2 (basic auth deprecated)
- Yahoo: enable App Passwords in account settings
- AOL: enable App Passwords

Store credentials in .env, load via pydantic-settings. NEVER hardcode.

## Implementation Steps

1. **Send test email via SES**
```python
import boto3, uuid
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

def send_test_email(to_addr: str, from_addr: str, subject: str, html: str, text: str) -> dict:
    test_id = f"ipt-{uuid.uuid4().hex[:12]}"
    msg = MIMEMultipart('alternative')
    msg['Subject'] = f"{subject} [{test_id}]"  # ID in subject for IMAP search
    msg['From'] = from_addr
    msg['To'] = to_addr
    msg['X-Test-ID'] = test_id
    msg['List-Unsubscribe'] = f'<mailto:unsub@{from_addr.split("@")[1]}>'
    msg.attach(MIMEText(text, 'plain', 'utf-8'))  # MUST include plaintext
    msg.attach(MIMEText(html, 'html', 'utf-8'))
    
    ses = boto3.client('ses', region_name='us-east-1')
    resp = ses.send_raw_email(Source=from_addr, Destinations=[to_addr], RawMessage={'Data': msg.as_string()})
    return {'message_id': resp['MessageId'], 'test_id': test_id}
```

2. **IMAP placement check**
```python
PROVIDERS = {
    'gmail':   {'host': 'imap.gmail.com',       'port': 993, 'inbox': 'INBOX', 'spam': '[Gmail]/Spam'},
    'outlook': {'host': 'outlook.office365.com', 'port': 993, 'inbox': 'INBOX', 'spam': 'Junk'},
    'yahoo':   {'host': 'imap.mail.yahoo.com',  'port': 993, 'inbox': 'INBOX', 'spam': 'Bulk Mail'},
    'aol':     {'host': 'imap.aol.com',          'port': 993, 'inbox': 'INBOX', 'spam': 'Bulk Mail'},
}
```
- Connect via IMAP4_SSL
- Search by SUBJECT containing the test_id (most reliable cross-provider)
- Check inbox folder first, then spam folder
- Poll every 15 seconds for up to 300 seconds
- Return: placement (inbox|spam|missing), folder, latency_seconds

3. **Orchestration** — Celery task that:
   a. Sends test email to all seed addresses
   b. Waits 30s initial delay (delivery time)
   c. Polls all seeds concurrently (use ThreadPoolExecutor since imaplib is blocking)
   d. Aggregates results: inbox_rate, spam_rate, missing_rate
   e. Stores in inbox_placement_tests + inbox_placement_results tables

## Critical Gotchas
- SES sandbox: only sends to verified addresses at 200/day, 1/sec. Request production access.
- Gmail limits 15 concurrent IMAP connections per account.
- Always LOGOUT IMAP connections in finally blocks to avoid resource leaks.
- Include BOTH plaintext and HTML MIME parts — HTML-only triggers SpamAssassin MIME_HTML_ONLY penalty.
- Embed test_id in SUBJECT, not just X-header, because IMAP header search is unreliable across providers.

## Test Requirements
- Mock SES send_raw_email with moto or unittest.mock
- Mock IMAP responses for inbox/spam/timeout scenarios
- Test concurrent polling with ThreadPoolExecutor
- Test aggregate rate calculations
