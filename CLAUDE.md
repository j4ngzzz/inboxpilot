# InboxPilot — Email Deliverability Diagnostic SaaS

## What This Is
SaaS tool that diagnoses email deliverability problems. Checks DNS auth (SPF/DKIM/DMARC), tests inbox placement across Gmail/Outlook/Yahoo, monitors blacklists, parses DMARC reports, and uses an LLM to generate plain-English fix recommendations.

## Stack
- **Backend:** Python 3.12, FastAPI, Celery + Redis, PostgreSQL (SQLModel ORM)
- **Frontend:** Next.js 14 + Tailwind (after MVP: Streamlit for rapid prototyping is acceptable)
- **Infra:** Railway or Fly.io, AWS SES for test emails, seed Gmail/Outlook/Yahoo accounts via IMAP
- **Key libs:** `checkdmarc`, `dnspython`, `parsedmarc`, `pydnsbl`, `aiospamc`, `dkimpy`, `pyspf`
- **LLM:** Anthropic Claude API (claude-sonnet-4-5-20250929) for diagnostic analysis

## Commands
```bash
# Dev
uvicorn app.main:app --reload --port 8000
celery -A app.workers.celery_app worker --loglevel=info
pytest -q                         # MUST pass before any task is done
pytest --cov=app --cov-report=term-missing

# Lint
ruff check . --fix
ruff format .
mypy app/ --strict
```

## Hard Rules
- Type hints on ALL functions. No exceptions.
- Every service module gets a corresponding test file in tests/.
- Never hardcode API keys or credentials. Use pydantic-settings + .env files.
- DNS operations MUST have timeout parameters (default 5s) and try/except for dns.resolver exceptions.
- IMAP connections MUST be wrapped in context managers or explicit logout in finally blocks.
- All Celery tasks MUST use bind=True with max_retries=3 and exponential backoff.
- LLM calls MUST return Pydantic-validated structured output, never raw strings.
- Database models use UUID primary keys, not auto-increment integers.
- API responses use standard envelope: {"data": ..., "error": null} or {"data": null, "error": "msg"}.

## Architecture
For detailed architecture, data schemas, and component specs: read `docs/architecture.md`
For database models and LLM input/output schemas: read `docs/schemas.md`
For implementation details of any specific component: read the matching `skills/<component>/SKILL.md`

## Project Structure
```
app/
├── main.py              # FastAPI app, CORS, lifespan
├── config.py            # Settings via pydantic-settings
├── api/routes/          # One file per resource
├── models/              # SQLModel database models
├── schemas/             # Pydantic request/response schemas
├── services/            # Business logic (dns_checker, inbox_tester, etc.)
├── workers/             # Celery app + task definitions
└── db/                  # Session factory, migrations
```
