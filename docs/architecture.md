# Architecture: InboxPilot

## System Overview

InboxPilot has two layers:
1. **Deterministic data collection** — DNS checks, blacklist queries, IMAP inbox placement, SpamAssassin scoring
2. **LLM analysis** — Structured JSON from layer 1 → Claude API → prioritized plain-English recommendations

This follows the collect-then-analyze pattern from Microsoft's RCA research (arXiv:2403.04123): deterministic collection, then LLM interpretation.

## Component Map

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│  Next.js UI  │────▶│  FastAPI API  │────▶│  PostgreSQL DB  │
└─────────────┘     └──────┬───────┘     └─────────────────┘
                           │
                    ┌──────▼───────┐
                    │  Celery +    │
                    │  Redis       │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┬──────────────┐
              ▼            ▼            ▼              ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
        │DNS Checker│ │Inbox Test│ │Blacklist │ │SpamAssassin│
        │(checkdmarc│ │(SES+IMAP)│ │(pydnsbl) │ │(aiospamc)  │
        │ dnspython)│ │          │ │          │ │            │
        └─────┬────┘ └────┬─────┘ └────┬─────┘ └─────┬──────┘
              │            │            │              │
              └────────────┴────────────┴──────────────┘
                                │
                         ┌──────▼───────┐
                         │ LLM Analyzer │
                         │ (Claude API) │
                         └──────────────┘
```

## Data Flow: Full Diagnostic Run

1. User adds domain via API → stored in `domains` table
2. Celery task `run_full_diagnostic` fires:
   a. DNS checks (SPF/DKIM/DMARC/MX/rDNS) via checkdmarc + dnspython → `dns_checks` table
   b. Blacklist checks for all sending IPs via pydnsbl → `blacklist_checks` table
   c. If inbox test requested: send via SES, poll IMAP seeds → `inbox_placement_tests` + `inbox_placement_results`
   d. If DMARC reports uploaded: parse via parsedmarc → `dmarc_reports` + `dmarc_report_records`
   e. Aggregate all results into diagnostic JSON
   f. Send to Claude API with system prompt → structured DiagnosticReport
   g. Compute composite health score → `health_scores` table
3. Return results via API / push via WebSocket

## Key Technical Decisions

- **IMAP over browser for inbox checking.** IMAP is fast (sub-second), reliable, scalable. Browser automation only if Gmail tab detection (Primary/Promotions) is absolutely needed later.
- **Gmail IMAP auth:** App Passwords for MVP seed accounts (enable 2FA → Security → App Passwords). OAuth2 XOAUTH2 for production. Gmail limits 15 concurrent IMAP connections.
- **Outlook IMAP:** OAuth2 required (basic auth deprecated). Spam folder = "Junk".
- **SES sandbox** limits to verified addresses at 200/day. Request production access during Phase 1.
- **Spamhaus blocks public DNS resolvers** (8.8.8.8, 1.1.1.1). Use a local recursive resolver or paid Spamhaus DQS.
- **SpamAssassin** runs as Docker sidecar, accessed via `aiospamc` for async integration.
- **Celery + Redis** for background jobs. FastAPI BackgroundTasks is insufficient for 1-5 minute diagnostic runs.

## IMAP Folder Mapping

| Provider | IMAP Host | Inbox | Spam |
|----------|-----------|-------|------|
| Gmail | imap.gmail.com:993 | INBOX | [Gmail]/Spam |
| Outlook | outlook.office365.com:993 | INBOX | Junk |
| Hotmail | imap-mail.outlook.com:993 | INBOX | Junk |
| Yahoo | imap.mail.yahoo.com:993 | INBOX | Bulk Mail |
| AOL | imap.aol.com:993 | INBOX | Bulk Mail |

## DNSBL Tier List (query in this order)

**Tier 1 (must-check):** zen.spamhaus.org, b.barracudacentral.org, bl.spamcop.net
**Tier 2 (important):** dnsbl.sorbs.net, dnsbl-1.uceprotect.net, psbl.surriel.com, truncate.gbudb.net
**Tier 3 (domain-level):** dbl.spamhaus.org, multi.surbl.org

## SpamAssassin Key Rules

| Rule | Score | Meaning |
|------|-------|---------|
| SPF_FAIL | +0.9 | SPF check failed |
| DKIM_VALID_AU | -0.1 | DKIM valid and aligned |
| BAYES_99 | +3.5 | Bayesian spam classifier confident |
| RCVD_IN_SBL | varies | Sender on Spamhaus SBL |
| MIME_HTML_ONLY | +0.1 | No plaintext alternative |

Default spam threshold: 5.0. Many providers use 3.0. Always include both HTML and plaintext MIME parts.

## Competitive Differentiation

The gap we exploit: no tool under $50/month combines DNS validation + inbox placement testing + DMARC analysis + LLM-powered plain-English diagnostics. GlockApps lacks DMARC. parsedmarc lacks inbox testing. Validity Everest starts at $525/month. We fill the middle.
