# How to Build InboxPilot with Claude Code
# A Complete Step-by-Step Walkthrough

Read from top to bottom. Follow every step in order. When you reach the end, you have
a deployed product.

---

## PART 1: UNDERSTANDING THE SETUP (Read Once, Then Start)

### What's in the scaffold zip

```
inboxpilot/
├── CLAUDE.md                          # Auto-loaded every session. Hard rules only (55 lines).
├── docs/
│   ├── architecture.md                # System design, data flows, technical decisions
│   └── schemas.md                     # Database models, LLM I/O schemas, API contracts
├── skills/
│   ├── dns-checker/SKILL.md           # Step-by-step: how to build DNS validation
│   ├── inbox-placement/SKILL.md       # Step-by-step: how to build inbox testing
│   ├── blacklist-monitor/SKILL.md     # Step-by-step: how to build DNSBL monitoring
│   ├── dmarc-parser/SKILL.md          # Step-by-step: how to build DMARC ingestion
│   ├── llm-analyzer/SKILL.md          # Step-by-step: how to build LLM diagnostics
│   └── spam-scorer/SKILL.md           # Step-by-step: how to build SpamAssassin
└── .claude/commands/
    ├── build-service.md               # Slash command template
    └── add-routes.md                  # Slash command template
```

### Why it's structured this way

Claude Code reads CLAUDE.md automatically every session — that's why it's short (55 lines
of hard rules only). The docs/ and skills/ folders are reference material that Claude reads
ONLY when you tell it to in your prompt. This matters because research shows bloated global
context hurts performance, while task-scoped skills improve it.

Rule: **every prompt you send should tell Claude exactly which files to read first.**

### Model cheat sheet

| Model | Command | Use When | Cost Ratio |
|-------|---------|----------|------------|
| Opus 4.6 high effort | `/model opus` then set effort to high | Architecture, complex debugging, multi-file reasoning | $$$$ |
| Opus Plan (hybrid) | `/model opusplan` | Planning in Opus, implementation in Sonnet automatically | $$$ |
| Sonnet 4.6 | `/model sonnet` | 90% of coding tasks — writing services, tests, routes | $$ |
| Haiku 4.5 | `/model haiku` | File reading, formatting, simple edits, running linters | $ |

**`opusplan`** is the sweet spot for most sessions. It uses Opus when you enter
Plan Mode (Shift+Tab twice) and auto-switches to Sonnet for code execution.

### Pro plan users

Opus requires "Extra Usage" enabled (pay-as-you-go). If you can't/won't enable it:
use `sonnet` for everything, and it will still work — just with less architectural
reasoning. The skills files compensate by telling Claude exactly what to build.

---

## PART 2: PRE-FLIGHT SETUP (Do This Once)

### Step 1: Unzip and enter project

```bash
# Unzip the scaffold wherever you keep projects
unzip inboxpilot-scaffold.zip -d ~/projects/
cd ~/projects/inboxpilot
```

### Step 2: Initialize git

```bash
git init
git add .
git commit -m "Initial scaffold: CLAUDE.md, docs, skills"
```

### Step 3: Create your .env file

```bash
cat > .env << 'EOF'
# LLM
ANTHROPIC_API_KEY=sk-ant-...

# AWS (for sending test emails via SES)
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
SES_FROM_ADDRESS=test@yourdomain.com

# Database
DATABASE_URL=postgresql+asyncpg://localhost:5432/inboxpilot

# Redis (for Celery task queue)
REDIS_URL=redis://localhost:6379/0

# Seed accounts for inbox placement testing (add yours)
GMAIL_SEED_1_EMAIL=seed1@gmail.com
GMAIL_SEED_1_PASSWORD=xxxx-xxxx-xxxx-xxxx
OUTLOOK_SEED_1_EMAIL=seed1@outlook.com
OUTLOOK_SEED_1_PASSWORD=...
YAHOO_SEED_1_EMAIL=seed1@yahoo.com
YAHOO_SEED_1_PASSWORD=...
EOF

echo ".env" >> .gitignore
git add .gitignore && git commit -m "Add .gitignore"
```

You don't need ALL seed accounts right now. The DNS checker, blacklist monitor, DMARC
parser, and LLM analyzer work without them. You only need seed accounts when you reach
the inbox placement session.

### Step 4: Set your default model

```bash
# Add to your shell profile (~/.zshrc or ~/.bashrc)
export ANTHROPIC_MODEL=opusplan

# Reload
source ~/.zshrc  # or source ~/.bashrc
```

This makes `opusplan` the default for every Claude Code session. You'll override
per-session where needed.

---

## PART 3: THE BUILD (Day 1 to Done)

Everything below is the linear build sequence. Each "step" is one Claude Code session.
Steps marked ⚡PARALLEL can run simultaneously in separate terminals.

---

### ═══════════════════════════════════════
### DAY 1: FOUNDATION
### ═══════════════════════════════════════

---

### STEP 1: Project Bootstrap

**Model:** `opus` with HIGH effort
**Time:** ~15 minutes
**Parallel:** No — this must finish first. Everything depends on it.
**Subagents:** No — this session is straightforward.

#### 1a. Open Claude Code

```bash
cd ~/projects/inboxpilot
claude --model opus
```

#### 1b. Set high effort

Type `/model`, select Opus, use left/right arrow keys to set effort to **high**.

#### 1c. Enter Plan Mode first

Press **Shift+Tab twice** to enter Plan Mode. Type:

```
Read docs/architecture.md and docs/schemas.md.

Plan the project bootstrap:
- pyproject.toml with all dependencies
- FastAPI app skeleton
- SQLModel database models for ALL tables in schemas.md
- Pydantic Settings config loading from .env
- Async SQLAlchemy engine + session factory
- Celery + Redis configuration
- Alembic migration setup
- Basic project directory structure per CLAUDE.md

Show me the plan. Do not write code yet.
```

#### 1d. Review the plan

Read what Claude proposes. If it looks right, exit Plan Mode (Shift+Tab twice again)
and tell it to execute:

```
Good plan. Execute it now. Create all the files.

Dependencies for pyproject.toml:
fastapi, uvicorn[standard], sqlmodel, asyncpg, psycopg2-binary, alembic,
celery[redis], redis, checkdmarc, dnspython, parsedmarc, pydnsbl, dkimpy,
pyspf, aiospamc, anthropic, boto3, pydantic-settings, httpx,
pytest, pytest-asyncio, pytest-cov, ruff, mypy, moto

After creating everything, run:
- ruff check .
- mypy app/ --strict (fix any errors)

Do NOT build any service logic. Just the skeleton.
```

#### 1e. Verify and commit

Wait for Claude to finish. Skim the files it created. Then:

```bash
git add -A
git commit -m "Project skeleton: FastAPI + SQLModel + Celery config"
```

#### 1f. Clean up for next step

Type `/clear` in Claude Code to reset context. Then type `exit` to quit.

---

### ═══════════════════════════════════════
### DAY 2: PARALLEL BATCH 1 (Three Services)
### ═══════════════════════════════════════

These three services have ZERO code dependencies on each other. Different skills,
different files, different database tables. Build them simultaneously.

---

#### Setup: Create git worktrees

```bash
cd ~/projects/inboxpilot
git worktree add ../inboxpilot-wt-dns   -b feat/dns-checker
git worktree add ../inboxpilot-wt-bl    -b feat/blacklist-monitor
git worktree add ../inboxpilot-wt-spam  -b feat/spam-scorer
```

Now open **three separate terminal windows/tabs**.

---

### STEP 2: DNS Checker Service ⚡PARALLEL (Terminal 1)

**Model:** `opusplan` (default)
**Time:** ~20 minutes
**Parallel:** YES — runs alongside Steps 3 and 4
**Subagents:** No — skill file provides all needed context

#### 2a. Open Claude Code in the worktree

```bash
# In Terminal 1
cd ~/projects/inboxpilot-wt-dns
claude
```

#### 2b. Enter Plan Mode (Shift+Tab twice), then prompt:

```
Read skills/dns-checker/SKILL.md and docs/schemas.md.

Plan the DNS authentication checker. I need:
- app/services/dns_checker.py
- app/schemas/dns.py (Pydantic request/response models)
- tests/test_dns_checker.py

Show me your plan before writing code.
```

#### 2c. Review plan, then exit Plan Mode and execute:

```
Good. Build it now.

Follow the SKILL.md implementation steps exactly:
1. Use checkdmarc as primary tool for full domain validation
2. Use dnspython for custom DKIM selector scanning (iterate common selectors)
3. Include scoring logic: 0-100 per category (SPF, DKIM, DMARC) with the
   exact thresholds from the SKILL.md
4. EVERY dns.resolver call must catch NXDOMAIN, NoAnswer, NoNameservers, Timeout
5. Use 5-second timeout default

Run pytest -q when done. Fix any failures.
Then run ruff check . --fix && ruff format .
```

#### 2d. When it finishes:

```bash
git add -A
git commit -m "feat: DNS checker service with scoring + tests"
```

Type `/clear` then `exit`.

---

### STEP 3: Blacklist Monitor ⚡PARALLEL (Terminal 2)

**Model:** `sonnet` (this is a simple library wrapper)
**Time:** ~15 minutes
**Parallel:** YES — runs alongside Steps 2 and 4
**Subagents:** No — straightforward, skill has exact code

#### 3a. Open Claude Code

```bash
# In Terminal 2
cd ~/projects/inboxpilot-wt-bl
claude --model sonnet
```

#### 3b. Prompt directly (no Plan Mode needed — simple task):

```
Read skills/blacklist-monitor/SKILL.md and docs/schemas.md.

Build the blacklist monitoring service:
- app/services/blacklist_checker.py
- tests/test_blacklist_checker.py

Follow the SKILL.md exactly:
1. Use pydnsbl as primary library for bulk async checking
2. Include manual DNSBL query function as fallback for custom list selection
3. Handle Spamhaus error codes: 127.255.255.252-255 are ERRORS, not listings
4. Check these DNSBLs in order:
   Tier 1: zen.spamhaus.org, b.barracudacentral.org, bl.spamcop.net
   Tier 2: dnsbl.sorbs.net, dnsbl-1.uceprotect.net, psbl.surriel.com
   Tier 3 (domain): dbl.spamhaus.org, multi.surbl.org
5. Mock DNS responses in tests (don't hit real DNSBLs in tests)

Run pytest -q when done. Fix failures.
Run ruff check . --fix && ruff format .
```

#### 3c. When it finishes:

```bash
git add -A
git commit -m "feat: Blacklist/DNSBL monitor with pydnsbl + manual fallback"
```

Type `/clear` then `exit`.

---

### STEP 4: SpamAssassin Scorer ⚡PARALLEL (Terminal 3)

**Model:** `sonnet` (short service, well-defined skill)
**Time:** ~15 minutes
**Parallel:** YES — runs alongside Steps 2 and 3
**Subagents:** No — simple, self-contained

#### 4a. Open Claude Code

```bash
# In Terminal 3
cd ~/projects/inboxpilot-wt-spam
claude --model sonnet
```

#### 4b. Prompt directly:

```
Read skills/spam-scorer/SKILL.md.

Build the spam scoring service:
- app/services/spam_scorer.py
- docker-compose.yml (with SpamAssassin sidecar: image instantlinux/spamassassin, port 783)
- tests/test_spam_scorer.py

Follow the SKILL.md exactly:
1. Use aiospamc for async SpamAssassin integration
2. Connect to spamassassin host on port 783
3. Parse individual rules from the report text using regex
4. Return dict with: score, threshold, is_spam, rules list
5. Mock aiospamc responses in tests

Run pytest -q when done. Fix failures.
Run ruff check . --fix && ruff format .
```

#### 4c. When it finishes:

```bash
git add -A
git commit -m "feat: SpamAssassin scorer with aiospamc + Docker sidecar"
```

Type `/clear` then `exit`.

---

### STEP 5: Merge Parallel Batch 1

**Wait for ALL three terminals to finish.** Then in any terminal:

```bash
cd ~/projects/inboxpilot

# Merge each feature branch
git merge feat/dns-checker -m "Merge DNS checker"
git merge feat/blacklist-monitor -m "Merge blacklist monitor"
git merge feat/spam-scorer -m "Merge SpamAssassin scorer"

# Clean up worktrees
git worktree remove ../inboxpilot-wt-dns
git worktree remove ../inboxpilot-wt-bl
git worktree remove ../inboxpilot-wt-spam

# Quick sanity check — all tests pass together
cd ~/projects/inboxpilot
# (activate your venv / install deps if needed)
pytest -q
```

If you get merge conflicts (very unlikely — each branch touched different files),
they'll be trivial to resolve since the services don't share code.

---

### ═══════════════════════════════════════
### DAY 3: PARALLEL BATCH 2 (Two Services)
### ═══════════════════════════════════════

---

#### Setup: Create worktrees for batch 2

```bash
cd ~/projects/inboxpilot
git worktree add ../inboxpilot-wt-inbox -b feat/inbox-placement
git worktree add ../inboxpilot-wt-dmarc -b feat/dmarc-parser
```

Open **two terminal windows/tabs**.

---

### STEP 6: Inbox Placement Tester ⚡PARALLEL (Terminal 1)

**Model:** `opusplan` with effort set to HIGH (this is the most complex service)
**Time:** ~30 minutes
**Parallel:** YES — runs alongside Step 7
**Subagents:** YES — use one to check batch 1 patterns before building

#### 6a. Open Claude Code

```bash
# In Terminal 1
cd ~/projects/inboxpilot-wt-inbox
claude
```

#### 6b. Set model and effort

```
/model opusplan
```
Then `/model` again, select Opus, set effort slider to **high** with arrow keys.

#### 6c. Use a subagent FIRST to learn existing patterns

This is a critical step. The inbox tester should follow the same patterns as the
DNS checker and blacklist monitor you just built. Instead of Claude reading those
files in your main context (expensive), send a subagent:

```
Before we start, use a subagent to read these files and report back a summary:
- app/services/dns_checker.py
- app/services/blacklist_checker.py
- app/schemas/dns.py (if it exists)
- app/models/ (any model files)

Summarize: What patterns do these services follow? How are return values structured?
How are errors handled? What do the function signatures look like?

Don't build anything yet — just report back the patterns.
```

Wait for the subagent summary. Read it. Now Claude has the patterns without having
loaded hundreds of lines into your main context.

#### 6d. Enter Plan Mode (Shift+Tab twice):

```
Good. Now read skills/inbox-placement/SKILL.md and docs/architecture.md
(specifically the IMAP Folder Mapping table).

Plan the inbox placement tester following the same patterns the subagent found.
I need:
- app/services/inbox_tester.py
- app/workers/tasks.py (Celery task for the full send-then-poll flow)
- tests/test_inbox_tester.py

Key complexities to address in the plan:
- SES send_raw_email with unique test_id in SUBJECT (not just headers)
- Concurrent IMAP polling across multiple providers with ThreadPoolExecutor
- IMAP connection lifecycle (try/finally with explicit logout)
- 300-second timeout with 15-second polling intervals
- Gmail/Outlook/Yahoo/AOL folder differences

Show me the plan.
```

#### 6e. Review plan, exit Plan Mode, execute:

```
Good plan. Build it now.

CRITICAL REQUIREMENTS (from the SKILL.md):
1. Use send_raw_email (NOT send_email) so we can add X-Test-ID header
2. Also embed test_id in the Subject line — IMAP header search is unreliable
3. Include BOTH plaintext and HTML MIME parts (HTML-only triggers spam penalty)
4. Include List-Unsubscribe header
5. IMAP connections MUST be in try/finally with explicit conn.logout()
6. Gmail limits 15 concurrent IMAP connections — respect this
7. Use Celery task with bind=True, max_retries=3
8. Mock SES and IMAP in tests (use moto for SES, unittest.mock for IMAP)

Run pytest -q when done. Fix failures.
Run ruff check . --fix && ruff format .
```

#### 6f. When it finishes:

```bash
git add -A
git commit -m "feat: Inbox placement tester with SES + IMAP polling + Celery"
```

Type `/clear` then `exit`.

---

### STEP 7: DMARC Report Parser ⚡PARALLEL (Terminal 2)

**Model:** `sonnet` (parsedmarc does the heavy lifting)
**Time:** ~20 minutes
**Parallel:** YES — runs alongside Step 6
**Subagents:** YES — to match existing route patterns

#### 7a. Open Claude Code

```bash
# In Terminal 2
cd ~/projects/inboxpilot-wt-dmarc
claude --model sonnet
```

#### 7b. Use a subagent to check existing API route patterns

```
Use a subagent to read all files in app/api/routes/ and summarize:
- What patterns do existing routes follow?
- How is the response envelope structured?
- How are database sessions injected?
- How are errors returned?

Report back the patterns so I can match them.
```

#### 7c. After the subagent reports back, prompt:

```
Good. Now read skills/dmarc-parser/SKILL.md and docs/schemas.md.

Build the DMARC report ingestion:
- app/services/dmarc_parser.py
- app/api/routes/dmarc_reports.py with these endpoints:
  - POST /api/dmarc-reports/upload — accepts .xml, .gz, .zip files
  - GET /api/dmarc-reports/{domain_id}/summary — aggregate stats over time period
- tests/test_dmarc_parser.py (include a small sample DMARC XML file in tests/fixtures/)

Follow the SKILL.md exactly:
1. Use parsedmarc with offline=True (skip reverse DNS/GeoIP for speed)
2. Support .xml, .gz, .zip file formats
3. Map report data to dmarc_reports + dmarc_report_records tables
4. Follow the same API route patterns the subagent found
5. Calculate pass_rate from the record data

Run pytest -q when done. Fix failures.
Run ruff check . --fix && ruff format .
```

#### 7d. When it finishes:

```bash
git add -A
git commit -m "feat: DMARC report parser with parsedmarc + upload API"
```

Type `/clear` then `exit`.

---

### STEP 8: Merge Parallel Batch 2

**Wait for BOTH terminals to finish.** Then:

```bash
cd ~/projects/inboxpilot

git merge feat/inbox-placement -m "Merge inbox placement tester"
git merge feat/dmarc-parser -m "Merge DMARC parser"

git worktree remove ../inboxpilot-wt-inbox
git worktree remove ../inboxpilot-wt-dmarc

# Sanity check
pytest -q
```

---

### ═══════════════════════════════════════
### DAY 4: SEQUENTIAL BUILDS (API + LLM)
### ═══════════════════════════════════════

From here on, each step depends on the previous ones. No more parallel.

---

### STEP 9: DNS API Routes

**Model:** `sonnet` (mechanical — following established patterns)
**Time:** ~15 minutes
**Parallel:** No
**Subagents:** No — patterns are established by now

#### 9a. Open Claude Code

```bash
cd ~/projects/inboxpilot
claude --model sonnet
```

#### 9b. Prompt:

```
Read docs/schemas.md for the API response envelope pattern.
Read app/services/dns_checker.py to see the available functions.
Read one existing route file in app/api/routes/ for the pattern to follow.

Create API routes for domain health checking:
- app/api/routes/domains.py with:
  - POST /api/domains — add domain to monitor (store in domains table)
  - GET /api/domains/{domain}/health — run DNS check, return results
  - GET /api/domains/{domain}/health/history — return historical checks
- tests/test_routes_domains.py

Use the response envelope: {"data": ..., "error": null}
Register the router in app/main.py.

Run pytest -q when done. Fix failures.
Run ruff check . --fix && ruff format .
```

#### 9c. Commit:

```bash
git add -A
git commit -m "feat: Domain health check API routes"
```

Type `/clear` (stay in Claude Code for next step).

---

### STEP 10: LLM Diagnostic Analyzer

**Model:** `opusplan` (prompt engineering needs careful thought)
**Time:** ~20 minutes
**Parallel:** No — needs to understand all service outputs
**Subagents:** YES — critical here to understand all service output shapes without
filling context with 6 service files

#### 10a. Switch model:

```
/model opusplan
```

#### 10b. Use a subagent to map all service outputs:

```
Use a subagent to read ALL files in app/services/ and for each service, summarize:
- Function name and signature
- What it returns (exact dict/model structure)
- What errors it can raise

I need this to build the LLM analyzer that consumes all their outputs.
Report back a concise summary — just the return shapes, not the full code.
```

#### 10c. After subagent reports, enter Plan Mode (Shift+Tab twice):

```
Good. Now read skills/llm-analyzer/SKILL.md and docs/schemas.md
(specifically the LLM input/output schemas and system prompt).

Plan the LLM diagnostic analyzer that:
1. Takes structured data from all services (shapes summarized by the subagent)
2. Assembles the diagnostic JSON matching the input schema in docs/schemas.md
3. Sends to Claude API (claude-sonnet-4-5-20250929)
4. Returns Pydantic-validated DiagnosticReport
5. Has retry logic for malformed output
6. Has fallback for API failures

Show me the plan.
```

#### 10d. Review plan, exit Plan Mode, execute:

```
Build it:
- app/services/llm_analyzer.py
- app/schemas/diagnostics.py (Finding + DiagnosticReport Pydantic models)
- tests/test_llm_analyzer.py

REQUIREMENTS:
1. Use the Anthropic Python SDK (import anthropic)
2. Use claude-sonnet-4-5-20250929 as the model (good enough for analysis, cheap)
3. System prompt from docs/schemas.md
4. Strip markdown fencing from LLM response before JSON parsing
5. On ValidationError: retry ONCE with a correction prompt
6. On API error: return fallback report with deterministic findings only
7. Include an assemble_diagnostic_json() function that combines all service outputs
   into the input schema format

Run pytest -q when done. Fix failures.
Run ruff check . --fix && ruff format .
```

#### 10e. Commit:

```bash
git add -A
git commit -m "feat: LLM diagnostic analyzer with retry + fallback"
```

Type `/clear`.

---

### ═══════════════════════════════════════
### DAY 5: ORCHESTRATION (The Hardest Part)
### ═══════════════════════════════════════

---

### STEP 11: Full Diagnostic Orchestration

**Model:** `opus` with HIGH effort (the entire session)
**Time:** ~30-40 minutes
**Parallel:** No — this glues everything together
**Subagents:** YES — use TWO subagents before building anything

This is the most complex session. It ties all 6 services into a single Celery task
pipeline with WebSocket progress updates. Opus high effort the entire time.

#### 11a. Open Claude Code

```bash
cd ~/projects/inboxpilot
claude --model opus
```

Set effort to **high** via `/model` → arrow keys.

#### 11b. Subagent 1 — Map all service interfaces:

```
Use a subagent to read every file in app/services/ and summarize for each:
- The main function to call
- Its parameters
- Its return type/shape
- Any async vs sync distinction

Report back as a concise table. Don't include full code.
```

#### 11c. Subagent 2 — Check existing Celery setup:

```
Use a subagent to read app/workers/tasks.py and app/workers/celery_app.py (if it exists)
and summarize:
- How is Celery configured?
- Are there existing tasks? What patterns do they follow?
- How is Redis connected?

Report back.
```

#### 11d. Now enter Plan Mode (Shift+Tab twice):

```
I have the full picture from the subagents. Now read docs/architecture.md
(the "Data Flow: Full Diagnostic Run" section) and docs/schemas.md
(the LLM diagnostic input JSON schema).

Plan the full diagnostic orchestration:

1. Update app/workers/tasks.py with a run_full_diagnostic Celery task that:
   - Takes domain_id
   - Runs DNS checks → stores in dns_checks
   - Runs blacklist checks for all sending_ips → stores in blacklist_checks
   - Optionally runs inbox placement test → stores results
   - Optionally runs SpamAssassin scoring
   - Assembles the diagnostic JSON from ALL results (matching docs/schemas.md input schema)
   - Sends to llm_analyzer → gets DiagnosticReport
   - Computes and stores composite health_score
   - Publishes progress to Redis pubsub at each step

2. Create app/api/routes/diagnostics.py:
   - POST /api/diagnostics/{domain} — triggers run_full_diagnostic Celery task
   - GET /api/diagnostics/{domain}/latest — returns latest results
   - WebSocket /ws/diagnostic/{task_id} — streams progress from Redis pubsub

3. Create tests/test_diagnostic_orchestration.py

Show me the detailed plan before coding.
```

#### 11e. Review plan carefully (this is the critical one). Then execute:

```
Good plan. Build it.

REQUIREMENTS:
1. Celery task: bind=True, max_retries=3, exponential backoff
2. Publish progress to Redis channel "diagnostic:{task_id}" at each step:
   {"step": "dns_check", "status": "running"/"completed"/"failed", "progress": 0.2}
3. Each step should be try/excepted independently — one failure doesn't stop others
4. The diagnostic JSON assembly must exactly match docs/schemas.md input schema
5. Health score formula: start at 100, CRITICAL=-30, HIGH=-20, MEDIUM=-10, LOW=-5
6. WebSocket endpoint subscribes to Redis pubsub and forwards messages
7. All API responses use the standard envelope

Run pytest -q when done. Fix failures.
Run ruff check . --fix && ruff format .
```

#### 11f. Commit:

```bash
git add -A
git commit -m "feat: Full diagnostic orchestration with Celery + WebSocket progress"
```

Type `/clear` then `exit`.

---

### ═══════════════════════════════════════
### DAY 6: FRONTEND
### ═══════════════════════════════════════

---

### STEP 12: Streamlit MVP Frontend

**Model:** `sonnet` (UI work, fast iteration)
**Time:** ~25 minutes
**Parallel:** No
**Subagents:** YES — to map the API endpoints

#### 12a. Open Claude Code

```bash
cd ~/projects/inboxpilot
claude --model sonnet
```

#### 12b. Subagent to map all API endpoints:

```
Use a subagent to read all files in app/api/routes/ and summarize:
- Every endpoint (method, path, what it accepts, what it returns)
- The response envelope structure
- Any WebSocket endpoints

I need this to build the frontend.
```

#### 12c. After subagent reports, prompt:

```
Build a Streamlit frontend in app/frontend/streamlit_app.py.

Pages/sections:
1. LANDING: Big text input for domain name, green "Check Domain Health" button
2. FREE RESULTS: After check completes, show:
   - Overall health score as a big colored number (green >80, yellow 50-80, red <50)
   - SPF/DKIM/DMARC status as pass/fail badges
   - Blacklist status (clean or listed with details)
   - LLM diagnostic summary as plain text
   - Expandable sections for each finding with severity badge + recommendation
3. INBOX PLACEMENT (if results exist):
   - Table: Provider | Placement | Latency
   - Colored cells: green=inbox, red=spam, grey=missing
4. FULL DIAGNOSTIC button: triggers POST /api/diagnostics/{domain}, shows
   real-time progress via WebSocket connection

Use httpx for API calls. Use st.status() for progress indication.
Target the FastAPI backend at http://localhost:8000.
Keep styling simple — Streamlit defaults + color coding.

Don't over-engineer. This is the MVP.
```

#### 12d. Commit:

```bash
git add -A
git commit -m "feat: Streamlit MVP frontend"
```

Type `/clear` then `exit`.

---

### ═══════════════════════════════════════
### DAY 7: DEPLOY + POLISH
### ═══════════════════════════════════════

---

### STEP 13: Docker + Deployment Config

**Model:** `sonnet` (mechanical infrastructure)
**Time:** ~20 minutes
**Parallel:** No
**Subagents:** No — straightforward

#### 13a. Open Claude Code

```bash
cd ~/projects/inboxpilot
claude --model sonnet
```

#### 13b. Prompt:

```
Read docs/architecture.md for infrastructure decisions.

Set up deployment:
1. Create Dockerfile (multi-stage build):
   - Stage 1: Python 3.12-slim, install dependencies
   - Stage 2: Copy app code, expose port 8000
   - CMD: uvicorn app.main:app --host 0.0.0.0 --port 8000

2. Update docker-compose.yml to include ALL services:
   - app (FastAPI, port 8000)
   - celery_worker (same image, different CMD: celery -A app.workers.celery_app worker)
   - redis (redis:alpine, port 6379)
   - postgres (postgres:16-alpine, port 5432, with volume)
   - spamassassin (instantlinux/spamassassin, port 783)
   - streamlit (same image, CMD: streamlit run app/frontend/streamlit_app.py, port 8501)

3. Create .env.example (same as .env but with placeholder values)

4. Add health check endpoint: GET /health returns {"status": "ok"}

5. Create railway.toml OR fly.toml (pick whichever you prefer, Railway is simpler)

6. Update app/main.py:
   - Add CORS middleware allowing configurable origins
   - Add /health endpoint
   - Add startup/shutdown lifespan events

Do NOT include any real secrets. All credentials come from environment variables.
```

#### 13c. Commit:

```bash
git add -A
git commit -m "feat: Docker + deployment config"
```

Type `/clear` (stay in Claude Code for next step).

---

### STEP 14: Final Validation + Cleanup

**Model:** `opus` with HIGH effort (final quality check)
**Time:** ~15 minutes
**Parallel:** No
**Subagents:** YES — for comprehensive code review

#### 14a. Switch to Opus:

```
/model opus
```

Set effort to **high**.

#### 14b. Subagent for code review:

```
Use a subagent to read every Python file in app/ and tests/ and check for:
1. Any hardcoded credentials or API keys
2. Missing type hints
3. DNS operations without timeout or error handling
4. IMAP connections not in try/finally blocks
5. Celery tasks missing bind=True or max_retries
6. Any TODO or FIXME comments that need resolution
7. Missing test files for any service

Report back all issues found.
```

#### 14c. Fix whatever the subagent found:

```
Fix all the issues the subagent identified. For each fix:
1. Make the change
2. Run the relevant test
3. Confirm it passes

After all fixes, run the full test suite: pytest -q --cov=app --cov-report=term-missing
Then run: ruff check . && mypy app/ --strict
```

#### 14d. Final commit:

```bash
git add -A
git commit -m "chore: Final cleanup and validation"
```

Type `exit`.

---

### STEP 15: Ship It

This step is you, not Claude Code.

```bash
# Test locally with Docker
docker-compose up --build

# In a browser, go to http://localhost:8501 (Streamlit)
# Type a domain, hit Check. Verify it works end-to-end.

# Deploy to Railway (or your platform of choice)
railway login
railway init
railway up

# Or Fly.io
fly launch
fly deploy
```

Post-launch distribution (do within 48 hours):
1. Create a free domain health checker page (just the landing page with the check)
2. Submit to Product Hunt
3. Post to r/coldEmail: "I built a free tool that checks if your domain passes
   Gmail's 2025 sender requirements" (provide genuine value, not spam)
4. Post to r/Entrepreneur with your build story
5. Write "Email Deliverability in 2026" blog post targeting SEO

---

## QUICK REFERENCE: Session Summary Table

| Step | What | Model | Effort | Parallel | Subagents | Day |
|------|------|-------|--------|----------|-----------|-----|
| 1 | Project bootstrap | opus | high | No | No | 1 |
| 2 | DNS Checker | opusplan | medium | ⚡ Term 1 | No | 2 |
| 3 | Blacklist Monitor | sonnet | — | ⚡ Term 2 | No | 2 |
| 4 | SpamAssassin Scorer | sonnet | — | ⚡ Term 3 | No | 2 |
| 5 | Merge batch 1 | (git only) | — | No | No | 2 |
| 6 | Inbox Placement | opusplan | high | ⚡ Term 1 | ✅ patterns | 3 |
| 7 | DMARC Parser | sonnet | — | ⚡ Term 2 | ✅ patterns | 3 |
| 8 | Merge batch 2 | (git only) | — | No | No | 3 |
| 9 | DNS API Routes | sonnet | — | No | No | 4 |
| 10 | LLM Analyzer | opusplan | medium | No | ✅ service shapes | 4 |
| 11 | Orchestration | opus | high | No | ✅✅ two agents | 5 |
| 12 | Frontend | sonnet | — | No | ✅ API map | 6 |
| 13 | Docker + Deploy | sonnet | — | No | No | 7 |
| 14 | Final Validation | opus | high | No | ✅ code review | 7 |
| 15 | Ship It | (you) | — | No | No | 7 |

---

## TROUBLESHOOTING

### "Claude is ignoring my skill file"
Your CLAUDE.md might be too long or conflicting. Check that it's still ~55 lines.
If you've added things to it, prune back. The skill file should be the authority
for each service — CLAUDE.md just has hard rules.

### "Context window getting full mid-session"
Type `/compact Focus on completing the current service module and its tests.`
This summarizes older conversation while preserving what matters.
If that's not enough, commit what you have, `/clear`, and start a new session
to continue from where you left off.

### "Tests are failing after merge"
Run `pytest -q --tb=short` to see which tests fail. Usually it's import paths.
Open a new Claude Code session with `sonnet` and paste the error output:
```
These tests are failing after merging branches. Read the error output and fix
the import issues. Do NOT change test logic — just fix paths/imports.
[paste error output]
```

### "Claude built something that doesn't match the skill"
This happens when context is polluted. The fix:
1. `/rewind` to before Claude started building
2. `/clear` to reset
3. Start a fresh session and be more explicit: "Follow the SKILL.md
   implementation steps EXACTLY. Do not deviate."

### "Merge conflicts between parallel branches"
Very unlikely since branches touch different files. If it happens:
```bash
# See what conflicts exist
git status

# The conflicts will be in different directories, so they're trivial:
# Just accept both changes (they don't overlap logically)
git checkout --theirs <file>  # or --ours depending on which you want
git add <file>
git merge --continue
```

### "I'm on Pro plan and running out of Opus quota"
Switch the three Opus sessions (1, 11, 14) to `sonnet`. The skill files
contain enough procedural detail that Sonnet can handle them — you'll just
need to be more explicit in your prompts. The critical trade-off is Session 11
(orchestration) where Opus makes the biggest difference.

### "I want to add a feature after shipping"
Follow the same pattern:
1. Create a new skill file in `skills/<feature-name>/SKILL.md`
2. Create a git branch
3. Open Claude Code, point it to the skill
4. Build, test, commit, merge

---

## ESTIMATED COST

With the model strategy above (opusplan default, opus for complex sessions):

| Component | Estimated Cost |
|-----------|---------------|
| Opus sessions (3 × ~$2-4) | ~$8-12 |
| Sonnet sessions (8 × ~$1-2) | ~$8-16 |
| Subagent overhead | ~$2-4 |
| Debugging/iteration buffer | ~$5-10 |
| **Total Claude Code API** | **~$23-42** |
| Railway/Fly hosting (month 1) | ~$5-20 |
| AWS SES (first 1000 emails) | ~$0.10 |
| **Total to shipped product** | **~$30-65** |
