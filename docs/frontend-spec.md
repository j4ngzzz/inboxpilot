# InboxPilot — Frontend Specification

> **Audience:** A frontend developer (or AI tool) with **zero access** to the backend codebase.
> This document contains every API contract, page design, state flow, and integration detail needed to build the production Next.js frontend from scratch.

---

## Table of Contents

1. [Overview & Setup](#1-overview--setup)
2. [Complete API Reference](#2-complete-api-reference)
3. [WebSocket Protocol](#3-websocket-protocol)
4. [Known Backend Gaps & Workarounds](#4-known-backend-gaps--workarounds)
5. [Authentication Strategy](#5-authentication-strategy)
6. [Page-by-Page Specifications](#6-page-by-page-specifications)
7. [Shared Components](#7-shared-components)
8. [Design Tokens](#8-design-tokens)
9. [Error Handling Patterns](#9-error-handling-patterns)
10. [State Management & Project Structure](#10-state-management--project-structure)
11. [Reference Implementation Snippets](#11-reference-implementation-snippets)

---

## 1. Overview & Setup

### Purpose

InboxPilot is a SaaS tool that diagnoses email deliverability problems. The frontend provides:

- Domain registration and DNS health checking (SPF/DKIM/DMARC)
- Full diagnostic orchestration with real-time WebSocket progress
- DMARC report upload and analysis
- LLM-generated plain-English fix recommendations

### Tech Stack

| Layer | Technology |
|---|---|
| Framework | Next.js 14 (App Router) |
| Styling | Tailwind CSS |
| Data Fetching | TanStack Query (React Query) v5 |
| State Management | Zustand (client-side domain list + user identity) |
| WebSocket | Native WebSocket API via custom hook |
| Forms | React Hook Form (optional) |
| Language | TypeScript (strict mode) |

### Backend Connection

| Setting | Value |
|---|---|
| Base URL | `http://localhost:8000` |
| WebSocket URL | `ws://localhost:8000` |
| CORS | Backend allows `http://localhost:3000` and `http://localhost:8501` |

### Universal Response Envelope

**Every** API endpoint (except `GET /health`) wraps its response in this envelope:

```typescript
interface APIResponse<T> {
  data: T | null;
  error: string | null;
  meta: Record<string, unknown> | null;
}
```

**Rules:**
- If `error` is non-null, `data` is null — display the error message.
- If `data` is non-null, `error` is null — use the data.
- `meta` is optional and contains supplementary info (e.g., `websocket_url`).

---

## 2. Complete API Reference

### 2.1 `GET /health` — Liveness Check

**Not wrapped in the API envelope.** Returns a plain JSON object.

```typescript
// Response (direct, no envelope)
interface HealthResponse {
  status: "ok";
}
```

**Timing:** Instant (<50ms).

---

### 2.2 `POST /api/domains` — Register Domain

Register a domain for monitoring. Must be called before any other domain-specific endpoint.

**Request:**

```typescript
interface DomainCreateRequest {
  domain: string;                  // e.g. "example.com"
  user_id: string;                 // UUID v4 (see Section 5)
  sending_ips?: string[];          // default: []
  dkim_selectors?: string[];       // default: ["google", "selector1", "selector2"]
  monitoring_enabled?: boolean;    // default: true
}
```

**Response:** `APIResponse<DomainResponse>`

```typescript
interface DomainResponse {
  id: string;                      // UUID — save this, needed for DMARC upload
  domain: string;
  user_id: string;                 // UUID
  sending_ips: string[];
  dkim_selectors: string[];
  monitoring_enabled: boolean;
  created_at: string;              // ISO 8601 datetime
}
```

**Error cases:**
- `"Domain 'example.com' already exists"` — domain was previously registered. This is **not** a fatal error; the domain is usable. See [Section 11.2](#112-domain-registration-helper) for handling.

**Timing:** <200ms.

**Important:** There is no `GET /api/domains` endpoint. See [Section 4.1](#41-no-get-apidomains-endpoint).

---

### 2.3 `GET /api/domains/{domain}/health` — Live DNS Health Check

Performs a **live** DNS lookup (SPF, DKIM, DMARC, MX, STARTTLS, rDNS, DNSSEC) and persists the result.

**Path parameter:** `domain` — the domain string, e.g. `example.com`

**Response:** `APIResponse<DnsCheckResponse>`

```typescript
interface SpfResult {
  record: string | null;           // Raw SPF TXT record, or null if missing
  valid: boolean;
  dns_lookups: number;             // RFC 7208 limit is 10
  warnings: string[];              // e.g. ["Using ~all instead of -all"]
  score: number;                   // 0-100
}

interface DkimResult {
  records: Record<string, string>; // selector → record value
  valid: boolean;
  selectors_found: string[];
  score: number;                   // 0-100
}

interface DmarcResult {
  record: string | null;           // Raw DMARC TXT record
  valid: boolean;
  policy: string | null;           // "none" | "quarantine" | "reject"
  subdomain_policy: string | null; // "none" | "quarantine" | "reject"
  pct: number;                     // 0-100, default 100
  rua: string | null;              // Aggregate report URI
  score: number;                   // 0-100
}

interface MxHost {
  preference: number;              // Lower = higher priority
  hostname: string;
  tls: boolean;
}

interface DnsCheckResponse {
  domain: string;
  checked_at: string;              // ISO 8601
  spf: SpfResult;
  dkim: DkimResult;
  dmarc: DmarcResult;
  mx_hosts: MxHost[];
  has_starttls: boolean;
  reverse_dns_valid: boolean;
  dnssec_enabled: boolean;
  overall_score: number;           // 0-100 composite
}
```

**Error cases:**
- `"Domain 'example.com' not found"` — domain must be registered first via `POST /api/domains`.
- DNS timeout or resolver failure — returns error string from the exception.

**Timing:** 3–15 seconds (multiple DNS queries in sequence). **Show a loading skeleton.**

---

### 2.4 `GET /api/domains/{domain}/health/history` — DNS Check History

Returns all previous DNS check results for a domain, ordered by most recent first.

**Path parameter:** `domain` — the domain string

**Response:** `APIResponse<DnsCheckHistoryItem[]>`

```typescript
interface DnsCheckHistoryItem {
  id: string;                      // UUID
  domain_id: string;               // UUID
  checked_at: string;              // ISO 8601
  spf_valid: boolean;
  dkim_valid: boolean;
  dmarc_valid: boolean;
  dmarc_policy: string | null;     // "none" | "quarantine" | "reject"
  has_starttls: boolean;
  reverse_dns_valid: boolean;
  dnssec_enabled: boolean;
}
```

**Error cases:**
- `"Domain 'example.com' not found"` — domain must be registered first.

**Timing:** <500ms.

---

### 2.5 `POST /api/diagnostics/{domain}` — Trigger Full Diagnostic

Dispatches an asynchronous full diagnostic run (DNS + blacklist + optional inbox test + optional spam check + LLM analysis + health score). Returns immediately with a task ID.

**Path parameter:** `domain` — the domain string

**Request:**

```typescript
interface DiagnosticRequest {
  include_inbox_test?: boolean;       // default: false
  include_spam_check?: boolean;       // default: false
  from_address?: string | null;       // Required if include_inbox_test=true
  subject?: string | null;            // Email subject for inbox test
  html_body?: string | null;          // HTML content for inbox test
  text_body?: string | null;          // Plain text content for inbox test
  email_content_base64?: string | null; // Base64-encoded raw email for spam check
}
```

**Response:** `APIResponse<DiagnosticTriggerResponse>`

```typescript
interface DiagnosticTriggerResponse {
  task_id: string;                 // Celery task UUID — use for WebSocket
  status: "queued";
}
```

The `meta` field contains: `{ websocket_url: "/ws/diagnostic/{task_id}" }`

**Error cases:**
- `"Domain 'example.com' not found"` — domain must be registered first.

**Timing:** <500ms (just queues the task). The actual diagnostic runs 30s–5min in the background.

**After triggering:** Navigate to the diagnostic progress page and connect via WebSocket using the returned `task_id`.

---

### 2.6 `GET /api/diagnostics/{domain}/latest` — Latest Diagnostic Result

Returns the most recent health score for a domain. If no diagnostic has been run, returns a response with `health_score: null`.

**Path parameter:** `domain` — the domain string

**Response:** `APIResponse<DiagnosticSummaryResponse>`

```typescript
interface DiagnosticSummaryResponse {
  domain: string;
  domain_id: string;               // UUID
  task_id: string | null;          // null if no diagnostic run yet
  health_score: HealthScoreDetail | null; // null if no diagnostic run yet
  completed_at: string | null;     // ISO 8601, null if no diagnostic run yet
}

interface HealthScoreDetail {
  overall: number;                 // 0-100
  spf: number;                     // 0-100
  dkim: number;                    // 0-100
  dmarc: number;                   // 0-100
  blacklist: number;               // 0-100
  inbox_placement: number | null;  // 0-100 or null if not tested
  spam: number | null;             // SpamAssassin score (float) or null
  factors: HealthScoreFactors;
}

interface HealthScoreFactors {
  findings_count: number;
  llm_score: number | null;        // LLM's own 0-100 assessment
  total_blacklist_listings: number;
}
```

**Error cases:**
- `"Domain 'example.com' not found"` — domain must be registered first.

**Timing:** <500ms.

**Important limitation:** This endpoint only returns numeric scores and the `factors` summary. It does **NOT** return the full LLM report (findings, recommendations, priority_actions). See [Section 4.2](#42-no-full-llm-report-retrieval).

---

### 2.7 `POST /api/dmarc-reports/upload` — Upload DMARC Report

Upload a DMARC aggregate report file for parsing and storage.

**Query parameter:** `domain_id` (required) — UUID of the domain this report belongs to. Get this from the `DomainResponse.id` field after registering a domain.

**Request:** `multipart/form-data` with a single file field named `file`.

**Accepted file types:** `.xml`, `.gz`, `.zip`

**Response:** `APIResponse<DmarcUploadResponse>`

```typescript
interface DmarcUploadResponse {
  report_id: string;               // External report ID from the XML
  org_name: string;                // Reporting organization (e.g. "google.com")
  domain: string;                  // Policy domain
  total_messages: number;
  pass_count: number;
  fail_count: number;
  record_count: number;            // Number of source IP records in the report
}
```

**Error cases:**
- `"Unsupported file type '.pdf'. Must be .xml, .gz, or .zip"` — wrong file format.
- Parse errors from malformed XML — returns the exception message.

**Timing:** <2s for typical reports.

---

### 2.8 `GET /api/dmarc-reports/{domain_id}/summary` — DMARC Summary Stats

Returns aggregated DMARC statistics for a domain over a time window.

**Path parameter:** `domain_id` — UUID of the domain

**Query parameter:** `days` (optional, default: 30, min: 1, max: 365) — look-back window in days.

**Response:** `APIResponse<DmarcSummaryResponse>`

```typescript
interface DmarcSummaryResponse {
  domain_id: string;               // UUID
  days: number;
  total_reports: number;
  total_messages: number;
  pass_count: number;
  fail_count: number;
  pass_rate: number;               // 0.0 - 100.0 (percentage, 2 decimal places)
}
```

**Timing:** <500ms.

---

## 3. WebSocket Protocol

### Connection

```
URL: ws://localhost:8000/ws/diagnostic/{task_id}
```

Where `task_id` is the value returned by `POST /api/diagnostics/{domain}`.

### Message Format

Each message is a JSON string conforming to:

```typescript
interface DiagnosticProgress {
  task_id: string;
  step:
    | "started"
    | "dns_check"
    | "blacklist_check"
    | "inbox_placement"
    | "spam_scoring"
    | "llm_analysis"
    | "health_score"
    | "completed"
    | "failed";
  status: "started" | "in_progress" | "completed" | "failed";
  progress: number;                // 0-100
  detail?: string;                 // Human-readable status message
  error?: string;                  // Present only on failure
}
```

### Step Sequence with Progress Values

Messages arrive in this order. Each step fires 1–2 messages (in_progress, then completed/failed).

| Step | Status | Progress | Detail |
|---|---|---|---|
| `started` | `started` | 0 | "Diagnostic run starting" |
| `dns_check` | `in_progress` | 10 | "Running DNS checks" |
| `dns_check` | `completed` | 20 | "DNS checks complete" |
| `blacklist_check` | `in_progress` | 25 | "Checking blacklists" |
| `blacklist_check` | `completed` | 40 | "Blacklist checks complete" |
| `inbox_placement` | `in_progress` | 45 | "Running inbox placement test" |
| `inbox_placement` | `completed` | 55 | "Inbox placement test complete" |
| `spam_scoring` | `in_progress` | 60 | "Running spam analysis" |
| `spam_scoring` | `completed` | 70 | "Spam analysis complete" |
| `llm_analysis` | `in_progress` | 75 | "Running LLM analysis" |
| `llm_analysis` | `completed` | 85 | "LLM analysis complete" |
| `health_score` | `in_progress` | 90 | "Computing health score" |
| `health_score` | `completed` | 95 | "Health score computed" |
| `completed` | `completed` | 100 | "Diagnostic run complete" |

**Notes:**
- `inbox_placement` and `spam_scoring` steps are **skipped entirely** if the user did not enable them in the diagnostic request. Progress jumps directly from `blacklist_check(40)` to `llm_analysis(75)`.
- Any step can have `status: "failed"` with an `error` field. The diagnostic **continues** past individual step failures — only a `"failed"` in the `step` field (not just `status`) is terminal.

### Terminal Conditions

The WebSocket connection should be closed by the client when it receives either:
- `step === "completed"` — diagnostic finished successfully
- `step === "failed"` — diagnostic failed fatally (the Celery task itself errored)

The server closes the connection after sending a terminal message.

### Step Labels for UI

Use these human-readable labels in the progress checklist:

```typescript
const STEP_LABELS: Record<string, string> = {
  started: "Starting diagnostic…",
  dns_check: "Checking DNS records (SPF/DKIM/DMARC)…",
  blacklist_check: "Checking blacklists…",
  inbox_placement: "Testing inbox placement…",
  spam_scoring: "Scoring spam likelihood…",
  llm_analysis: "Running LLM analysis…",
  health_score: "Calculating health score…",
  completed: "Diagnostic complete!",
  failed: "Diagnostic failed.",
};
```

---

## 4. Known Backend Gaps & Workarounds

### 4.1 No `GET /api/domains` Endpoint

**Problem:** The dashboard page needs to display a list of all registered domains. There is no API endpoint to list domains — only `POST /api/domains` (create) exists.

**Workaround:** Store registered domains in `localStorage` after a successful `POST /api/domains` call (or after confirming a domain exists via the "already exists" error). Maintain a Zustand store backed by localStorage:

```typescript
interface DomainEntry {
  id: string;         // UUID from DomainResponse
  domain: string;
  createdAt: string;   // ISO 8601
}

// On successful POST /api/domains:
addDomain({ id: response.data.id, domain: response.data.domain, createdAt: response.data.created_at });

// On "already exists" error:
// The domain IS usable, but we don't get the UUID back.
// Store with a placeholder ID and fetch health to verify it works.
```

**Limitation:** The domain list is per-browser. Clearing localStorage loses the list. A future `GET /api/domains?user_id=X` endpoint would fix this.

### 4.2 No Full LLM Report Retrieval

**Problem:** `GET /api/diagnostics/{domain}/latest` returns `health_score.factors` with only `{ findings_count, llm_score, total_blacklist_listings }` — NOT the full LLM report. The detailed `DiagnosticReport` (findings, recommendations, priority_actions, summary) is produced by the Celery task but is **not persisted in a retrievable API**.

The `DiagnosticReport` schema (for reference — this is what the LLM produces internally):

```typescript
interface Finding {
  area: "SPF" | "DKIM" | "DMARC" | "Blacklist" | "Content" | "Infrastructure";
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  finding: string;
  impact: string;
  recommendation: string;
  technical_details: string;
}

interface DiagnosticReport {
  overall_health_score: number;    // 0-100
  summary: string;                 // Plain-English paragraph
  findings: Finding[];
  priority_actions: string[];      // Top 3 actions ordered by impact
}
```

**Workaround for MVP:** Display what IS available from the `health_score` object:
- 7 numeric score gauges (overall, spf, dkim, dmarc, blacklist, inbox_placement, spam)
- `factors.findings_count` — show as "X issues found"
- `factors.total_blacklist_listings` — show as "Listed on X blacklists"
- `factors.llm_score` — LLM's own health assessment

**What the UI cannot show (until backend is updated):**
- Individual finding cards with severity/impact/recommendation
- Priority action checklist
- Plain-English summary paragraph

---

## 5. Authentication Strategy

### Current State: No Authentication

All API endpoints are public. There are no auth headers, tokens, or sessions.

### MVP Approach: Anonymous User ID

Generate a UUID v4 in `localStorage` on first visit and use it as the `user_id` field when creating domains:

```typescript
function getOrCreateUserId(): string {
  const KEY = "inboxpilot_user_id";
  let userId = localStorage.getItem(KEY);
  if (!userId) {
    userId = crypto.randomUUID();
    localStorage.setItem(KEY, userId);
  }
  return userId;
}
```

This `user_id` is stored in the database but is not validated or used for access control.

### Production Recommendation (Not Implemented)

For production, implement:
- NextAuth.js with email/password or OAuth providers
- JWT tokens stored in httpOnly cookies
- Add `Authorization: Bearer <token>` header to all API requests
- Backend middleware to validate JWTs and scope queries to the authenticated user

---

## 6. Page-by-Page Specifications

### 6.1 Landing Page (`/`)

**Purpose:** Entry point. User enters a domain and gets an instant DNS health report.

**Layout:**
```
┌──────────────────────────────────────────────────┐
│  ✉️ InboxPilot                                   │
│  Email deliverability diagnostics                │
│                                                  │
│  ┌──────────────────────────┐ ┌───────────────┐  │
│  │ Enter your domain        │ │ Check Health  │  │
│  └──────────────────────────┘ └───────────────┘  │
│                                                  │
│  ─────────────────────────────────────────────── │
│                                                  │
│              ┌──────┐                            │
│              │  78  │  Overall Health Score       │
│              └──────┘                            │
│                                                  │
│    ✓ SPF      ✓ DKIM      ✗ DMARC               │
│    DMARC policy: none                            │
│                                                  │
│    ▶ SPF Details                                 │
│    ▶ DKIM Details                                │
│    ▶ DMARC Details                               │
│    ▶ MX / Transport                              │
│                                                  │
│  ─────────────────────────────────────────────── │
│                                                  │
│    [ Run Full Diagnostic ]                       │
│                                                  │
└──────────────────────────────────────────────────┘
```

**User Flow:**

1. User enters domain name (e.g. `example.com`) and clicks "Check Domain Health"
2. Fire-and-forget: `POST /api/domains` with `{ domain, user_id }`. Handle "already exists" silently — it means the domain is ready to use.
3. Call `GET /api/domains/{domain}/health`. Show loading skeleton (3–15s).
4. Display results:
   - **Health Score Ring:** Large centered number, color-coded (green ≥80, orange ≥50, red <50)
   - **Auth Badges:** Three inline badges for SPF, DKIM, DMARC — green checkmark if valid, red X if not
   - **Policy Badge:** Below DMARC badge, show policy with color (reject=green, quarantine=orange, none=red)
   - **Expandable Sections:** SPF Details, DKIM Details, DMARC Details, MX / Transport
5. If a previous diagnostic exists, call `GET /api/diagnostics/{domain}/latest` and show score breakdown
6. Show "Run Full Diagnostic" button → navigates to `/diagnostics/{taskId}` after triggering

**Expandable Section Content:**

**SPF Details:**
- Record: `v=spf1 include:_spf.google.com ~all`
- DNS lookups: 4 / 10
- Warnings (if any)

**DKIM Details:**
- Selectors found: google, selector1
- Record values per selector (code block)

**DMARC Details:**
- Record: `v=DMARC1; p=none; rua=mailto:...`
- Policy: none / quarantine / reject
- Subdomain policy
- PCT: 100%
- Aggregate reports to: (rua value)

**MX / Transport:**
- Table: Preference | Hostname | TLS (checkmark/X)
- STARTTLS: yes/no
- Reverse DNS valid: yes/no
- DNSSEC: yes/no

---

### 6.2 Dashboard (`/dashboard`)

**Purpose:** Overview of all registered domains with their latest health scores.

**Layout:**
```
┌──────────────────────────────────────────────────┐
│  Dashboard                    [ + Add Domain ]   │
│                                                  │
│  ┌──────────────┐  ┌──────────────┐              │
│  │ example.com  │  │ mysite.io    │              │
│  │   Score: 82  │  │  Score: 45   │              │
│  │   ✓✓✗        │  │  ✓✗✗         │              │
│  │  Last: 2h ago│  │  Last: 1d ago│              │
│  └──────────────┘  └──────────────┘              │
│                                                  │
└──────────────────────────────────────────────────┘
```

**Data Source:** Domain list from localStorage/Zustand store (see Section 4.1).

**On Load:** For each domain in the store, call `GET /api/diagnostics/{domain}/latest` in parallel to get the latest health score.

**Domain Card Contents:**
- Domain name
- Overall health score (color-coded)
- Mini auth badges (SPF/DKIM/DMARC) — requires a health check; optionally call `GET /api/domains/{domain}/health` or cache from a previous landing page visit
- "Last checked" relative time from `completed_at`
- Click card → navigate to `/domains/{domain}`

**"Add Domain" Modal:**
- Domain input field
- Calls `POST /api/domains` with `{ domain, user_id }`
- On success: add to Zustand store, close modal, card appears in grid
- On "already exists": add to store anyway (domain is usable), show info toast

**Empty State:** When no domains are stored:
- Illustration + "No domains yet"
- "Add your first domain to get started"
- Domain input inline (same as landing page)

---

### 6.3 Domain Detail (`/domains/[domain]`)

**Purpose:** Deep-dive into a single domain's health, DNS records, and DMARC reports.

**Three-tab layout:**

#### Tab 1: Health Overview

**Calls on load (parallel):**
1. `GET /api/diagnostics/{domain}/latest`
2. `GET /api/domains/{domain}/health`

**Content:**
- **7 Score Gauges** in a row: Overall, SPF, DKIM, DMARC, Blacklist, Inbox Placement, Spam
  - Each gauge shows the numeric score (0–100) with color coding
  - Null values (inbox_placement, spam) show as "—" or "N/A"
- **Factors Summary** from `health_score.factors`:
  - "X issues found" (findings_count)
  - "Listed on X blacklists" (total_blacklist_listings)
  - LLM health assessment: llm_score (if available)
- **Last diagnostic timestamp** from `completed_at`
- **"Run Full Diagnostic" Button** with expandable config panel:
  - Toggle: "Include inbox placement test" (`include_inbox_test`)
  - Toggle: "Include spam check" (`include_spam_check`)
  - If inbox test enabled: from_address, subject, html_body, text_body fields
  - If spam check enabled: file upload for raw email → base64 encode → `email_content_base64`
  - "Start Diagnostic" → `POST /api/diagnostics/{domain}` → navigate to `/diagnostics/{taskId}`

#### Tab 2: DNS Records

**Calls on load:**
1. `GET /api/domains/{domain}/health` (if not already loaded from Tab 1)
2. `GET /api/domains/{domain}/health/history`

**Content:**
- Full DNS check result (same expandable sections as landing page: SPF, DKIM, DMARC, MX)
- **History Timeline Table:**
  - Columns: Date | SPF | DKIM | DMARC | Policy | STARTTLS | rDNS | DNSSEC
  - Each boolean column shows ✓ or ✗
  - Policy column shows the policy string with color coding
  - Sorted by `checked_at` descending (most recent first)
- "Refresh" button to re-run `GET /api/domains/{domain}/health`

#### Tab 3: DMARC Reports

**Calls on load:**
- `GET /api/dmarc-reports/{domain_id}/summary?days=30`
  - Requires `domain_id` (UUID) — get this from the Zustand store's `DomainEntry.id`

**Content:**
- **Upload Zone:** Drag-and-drop file upload area
  - Accepts `.xml`, `.gz`, `.zip`
  - On upload: `POST /api/dmarc-reports/upload?domain_id={uuid}` with `multipart/form-data`
  - Show upload result: org_name, total_messages, pass/fail counts
- **Time Period Selector:** Dropdown for days parameter (7, 14, 30, 60, 90, 180, 365)
- **Summary Stats Cards:**
  - Total Reports (total_reports)
  - Total Messages (total_messages)
  - Pass Rate (pass_rate%) — with color coding (≥95% green, ≥80% orange, <80% red)
  - Pass Count / Fail Count
- **Empty State:** "No DMARC reports uploaded yet. Upload your first report above."

---

### 6.4 Diagnostic Progress (`/diagnostics/[taskId]`)

**Purpose:** Real-time progress display while a full diagnostic runs.

**Layout:**
```
┌──────────────────────────────────────────────────┐
│  Running Diagnostic for example.com              │
│                                                  │
│  ████████████████░░░░░░░░░░░░░░  55%             │
│                                                  │
│  ✓ Starting diagnostic…                          │
│  ✓ Checking DNS records (SPF/DKIM/DMARC)…        │
│  ✓ Checking blacklists…                          │
│  ● Testing inbox placement…                      │
│  ○ Running LLM analysis…                         │
│  ○ Calculating health score…                     │
│                                                  │
│  Detail: Running inbox placement test            │
│                                                  │
└──────────────────────────────────────────────────┘
```

**On mount:** Connect to `ws://localhost:8000/ws/diagnostic/{taskId}`

**UI Elements:**
- **Progress Bar:** 0–100% based on `progress` field, animated transitions
- **Step Checklist:** List of all steps with status icons:
  - ✓ (green) — completed
  - ● (blue, spinning) — in_progress
  - ✗ (red) — failed (show error on hover/expand)
  - ○ (gray) — pending
- **Detail Log:** Shows the latest `detail` message
- **Error Display:** If a step fails, show the `error` message inline but continue (individual step failures are non-fatal)

**On `step === "completed"`:**
- Close WebSocket
- Show success state with confetti or checkmark animation
- "View Results" button → navigate to `/domains/{domain}`

**On `step === "failed"`:**
- Close WebSocket
- Show error message prominently
- "Retry" button → call `POST /api/diagnostics/{domain}` again → restart progress page

**Timeout handling:** If no WebSocket message received for 60 seconds, show a warning: "Connection may have been lost. The diagnostic may still be running."

**Browser navigation:** Warn before leaving the page ("Diagnostic is still running. Leave anyway?")

---

## 7. Shared Components

| Component | Description | Key Props |
|---|---|---|
| `ScoreGauge` | Circular or semi-circular gauge showing a 0–100 score | `score: number`, `label: string`, `size?: "sm" \| "md" \| "lg"` |
| `AuthBadge` | Inline badge showing ✓/✗ with label | `label: string`, `valid: boolean` |
| `PolicyBadge` | Colored badge for DMARC policy | `policy: "none" \| "quarantine" \| "reject" \| null` |
| `DnsRecordCard` | Expandable card showing DNS record details | `title: string`, `children: ReactNode` |
| `StepProgress` | Checklist item with status icon | `label: string`, `status: "pending" \| "in_progress" \| "completed" \| "failed"`, `error?: string` |
| `FileDropZone` | Drag-and-drop file upload area | `accept: string[]`, `onFile: (file: File) => void`, `uploading: boolean` |
| `ErrorAlert` | Red alert banner for API errors | `message: string`, `onDismiss?: () => void` |
| `EmptyState` | Centered illustration with message and CTA | `title: string`, `description: string`, `action?: ReactNode` |
| `DomainInput` | Text input with validation for domain names | `onSubmit: (domain: string) => void`, `loading: boolean` |
| `StatCard` | Card showing a labeled metric value | `label: string`, `value: string \| number`, `color?: string` |
| `DataTable` | Generic sortable data table | `columns: Column[]`, `data: Row[]` |
| `Modal` | Overlay modal dialog | `open: boolean`, `onClose: () => void`, `title: string` |

---

## 8. Design Tokens

### Score Colors

| Condition | Tailwind Class | Use |
|---|---|---|
| Score ≥ 80 | `text-green-500` / `bg-green-500` | Healthy |
| Score ≥ 50 | `text-orange-500` / `bg-orange-500` | Needs attention |
| Score < 50 | `text-red-500` / `bg-red-500` | Critical |

### DMARC Policy Colors

| Policy | Tailwind Class | Meaning |
|---|---|---|
| `reject` | `text-green-600` / `bg-green-100` | Strictest — best |
| `quarantine` | `text-orange-600` / `bg-orange-100` | Moderate |
| `none` | `text-red-600` / `bg-red-100` | No enforcement — worst |

### Finding Severity Colors

| Severity | Tailwind Class | Deduction |
|---|---|---|
| CRITICAL | `text-red-700` / `bg-red-50` | -30 points |
| HIGH | `text-red-500` / `bg-red-50` | -20 points |
| MEDIUM | `text-amber-500` / `bg-amber-50` | -10 points |
| LOW | `text-blue-400` / `bg-blue-50` | -5 points |

### General Palette

- **Primary action:** `bg-blue-600 hover:bg-blue-700 text-white`
- **Destructive action:** `bg-red-600 hover:bg-red-700 text-white`
- **Card background:** `bg-white dark:bg-gray-800`
- **Page background:** `bg-gray-50 dark:bg-gray-900`
- **Border:** `border-gray-200 dark:border-gray-700`

### Typography

- **Page title:** `text-2xl font-bold`
- **Section header:** `text-xl font-semibold`
- **Card title:** `text-lg font-medium`
- **Body text:** `text-sm text-gray-600 dark:text-gray-400`
- **Caption/timestamp:** `text-xs text-gray-400`

---

## 9. Error Handling Patterns

### API Error Unwrapping

Every API call must check the envelope:

```typescript
async function apiCall<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`http://localhost:8000${url}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  }

  const envelope: APIResponse<T> = await res.json();

  if (envelope.error) {
    throw new ApiError(envelope.error);
  }

  return envelope.data as T;
}
```

### Error Categories

| Category | Example | UI Response |
|---|---|---|
| Network error | Backend unreachable | Red banner: "Could not connect to the server. Is the backend running?" |
| Business logic | "Domain 'x' not found" | Contextual error message near the relevant UI element |
| Validation | Invalid domain format | Inline form validation (client-side) |
| WebSocket disconnect | Connection lost mid-diagnostic | Warning banner + "The diagnostic may still be running in the background" |
| 404 (HTTP) | Wrong URL | "Something went wrong. Please try again." |
| Upload error | Unsupported file type | Error toast near the upload zone |
| Timeout | DNS check >30s | "This is taking longer than usual. DNS lookups can sometimes be slow." |

### Loading States

- **DNS health check (3–15s):** Full skeleton UI with pulsing placeholder cards
- **Diagnostic trigger (<500ms):** Button loading spinner
- **Diagnostic progress (30s–5min):** Full progress page with WebSocket updates
- **DMARC upload (<2s):** Upload progress indicator
- **History/summary (<500ms):** Brief loading spinner or skeleton rows

### Timeout Configuration

| Operation | Suggested Timeout | Behavior on Timeout |
|---|---|---|
| API calls (general) | 10s | Show error, allow retry |
| DNS health check | 30s | Show warning, may still complete |
| WebSocket connection | 5s initial | Show "Connecting..." then error |
| WebSocket inactivity | 60s | Show warning, keep connection open |
| File upload | 30s | Show error, allow re-upload |

---

## 10. State Management & Project Structure

### Client State (Zustand)

```typescript
interface AppState {
  // User identity
  userId: string;

  // Domain list (persisted to localStorage)
  domains: DomainEntry[];
  addDomain: (entry: DomainEntry) => void;
  removeDomain: (domain: string) => void;

  // Active diagnostic tracking
  activeDiagnostic: { taskId: string; domain: string } | null;
  setActiveDiagnostic: (d: { taskId: string; domain: string } | null) => void;
}

interface DomainEntry {
  id: string;        // UUID from backend (or placeholder if registered via "already exists")
  domain: string;
  createdAt: string;
}
```

### Server State (TanStack Query)

| Query Key | Endpoint | Stale Time | Refetch |
|---|---|---|---|
| `["health", domain]` | `GET /api/domains/{domain}/health` | 5 minutes | On window focus |
| `["health-history", domain]` | `GET /api/domains/{domain}/health/history` | 5 minutes | Manual |
| `["diagnostic", domain]` | `GET /api/diagnostics/{domain}/latest` | 2 minutes | On window focus |
| `["dmarc-summary", domainId, days]` | `GET /api/dmarc-reports/{domainId}/summary?days=N` | 5 minutes | After upload |

### Mutations

| Mutation | Endpoint | On Success |
|---|---|---|
| `registerDomain` | `POST /api/domains` | Add to Zustand store, invalidate queries |
| `triggerDiagnostic` | `POST /api/diagnostics/{domain}` | Navigate to progress page |
| `uploadDmarcReport` | `POST /api/dmarc-reports/upload` | Invalidate DMARC summary query |

### Next.js App Router File Structure

```
app/
├── layout.tsx                     # Root layout: Zustand provider, QueryClient provider, nav
├── page.tsx                       # Landing page (/)
├── dashboard/
│   └── page.tsx                   # Dashboard (/dashboard)
├── domains/
│   └── [domain]/
│       └── page.tsx               # Domain detail (/domains/[domain])
├── diagnostics/
│   └── [taskId]/
│       └── page.tsx               # Diagnostic progress (/diagnostics/[taskId])
├── globals.css                    # Tailwind imports
└── providers.tsx                  # QueryClientProvider + Zustand hydration

components/
├── ui/                            # Shared UI components (Section 7)
│   ├── ScoreGauge.tsx
│   ├── AuthBadge.tsx
│   ├── PolicyBadge.tsx
│   ├── DnsRecordCard.tsx
│   ├── StepProgress.tsx
│   ├── FileDropZone.tsx
│   ├── ErrorAlert.tsx
│   ├── EmptyState.tsx
│   ├── DomainInput.tsx
│   ├── StatCard.tsx
│   ├── DataTable.tsx
│   └── Modal.tsx
├── health/                        # Domain health display components
│   ├── HealthScoreRing.tsx
│   ├── AuthBadgeRow.tsx
│   ├── SpfDetails.tsx
│   ├── DkimDetails.tsx
│   ├── DmarcDetails.tsx
│   └── MxTransportDetails.tsx
├── diagnostic/                    # Diagnostic-specific components
│   ├── DiagnosticConfigPanel.tsx
│   ├── ProgressTracker.tsx
│   └── ScoreBreakdown.tsx
└── dmarc/                         # DMARC report components
    ├── ReportUploader.tsx
    └── SummaryStats.tsx

hooks/
├── useDiagnosticWebSocket.ts      # WebSocket hook (Section 11.1)
├── useRegisterDomain.ts           # Domain registration with "already exists" handling
└── useApiClient.ts                # Base API client with envelope unwrapping

lib/
├── api.ts                         # API client functions
├── store.ts                       # Zustand store definition
├── types.ts                       # All TypeScript interfaces from Section 2
└── constants.ts                   # Step labels, score thresholds, design tokens
```

---

## 11. Reference Implementation Snippets

### 11.1 WebSocket Hook

```typescript
import { useEffect, useRef, useState, useCallback } from "react";

interface DiagnosticProgress {
  task_id: string;
  step: string;
  status: string;
  progress: number;
  detail?: string;
  error?: string;
}

interface UseDiagnosticWebSocketReturn {
  progress: number;
  currentStep: string;
  detail: string;
  steps: Map<string, { status: string; error?: string }>;
  isComplete: boolean;
  isFailed: boolean;
  failureError: string | null;
}

export function useDiagnosticWebSocket(
  taskId: string | null
): UseDiagnosticWebSocketReturn {
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState("");
  const [detail, setDetail] = useState("");
  const [steps, setSteps] = useState<Map<string, { status: string; error?: string }>>(new Map());
  const [isComplete, setIsComplete] = useState(false);
  const [isFailed, setIsFailed] = useState(false);
  const [failureError, setFailureError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!taskId) return;

    const ws = new WebSocket(`ws://localhost:8000/ws/diagnostic/${taskId}`);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const msg: DiagnosticProgress = JSON.parse(event.data);

      setProgress(msg.progress);
      setCurrentStep(msg.step);
      if (msg.detail) setDetail(msg.detail);

      setSteps((prev) => {
        const next = new Map(prev);
        next.set(msg.step, { status: msg.status, error: msg.error });
        return next;
      });

      if (msg.step === "completed") {
        setIsComplete(true);
        ws.close();
      } else if (msg.step === "failed") {
        setIsFailed(true);
        setFailureError(msg.error ?? "Unknown error");
        ws.close();
      }
    };

    ws.onerror = () => {
      setIsFailed(true);
      setFailureError("WebSocket connection error");
    };

    return () => {
      ws.close();
    };
  }, [taskId]);

  return { progress, currentStep, detail, steps, isComplete, isFailed, failureError };
}
```

### 11.2 Domain Registration Helper

Handles the "already exists" case gracefully:

```typescript
import { apiCall } from "@/lib/api";
import { useAppStore } from "@/lib/store";

interface RegisterDomainResult {
  success: boolean;
  alreadyExisted: boolean;
  domainId: string | null;
}

export async function registerDomain(
  domain: string,
  userId: string
): Promise<RegisterDomainResult> {
  try {
    const response = await apiCall<DomainResponse>("/api/domains", {
      method: "POST",
      body: JSON.stringify({
        domain: domain.toLowerCase().trim(),
        user_id: userId,
      }),
    });

    return {
      success: true,
      alreadyExisted: false,
      domainId: response.id,
    };
  } catch (error) {
    if (error instanceof ApiError && error.message.includes("already exists")) {
      // Domain is usable — not a real error
      return {
        success: true,
        alreadyExisted: true,
        domainId: null, // We don't get the ID back from this error
      };
    }
    throw error;
  }
}
```

### 11.3 DMARC File Upload Helper

```typescript
export async function uploadDmarcReport(
  file: File,
  domainId: string
): Promise<DmarcUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(
    `http://localhost:8000/api/dmarc-reports/upload?domain_id=${domainId}`,
    {
      method: "POST",
      body: formData,
      // Do NOT set Content-Type header — browser sets it with boundary
    }
  );

  if (!res.ok) {
    throw new Error(`Upload failed: HTTP ${res.status}`);
  }

  const envelope: APIResponse<DmarcUploadResponse> = await res.json();

  if (envelope.error) {
    throw new ApiError(envelope.error);
  }

  return envelope.data as DmarcUploadResponse;
}
```

### 11.4 API Client with Envelope Unwrapping

```typescript
export class ApiError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiError";
  }
}

interface APIResponse<T> {
  data: T | null;
  error: string | null;
  meta: Record<string, unknown> | null;
}

const BASE_URL = "http://localhost:8000";

export async function apiCall<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const url = `${BASE_URL}${path}`;

  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  }

  const envelope: APIResponse<T> = await res.json();

  if (envelope.error !== null) {
    throw new ApiError(envelope.error);
  }

  if (envelope.data === null) {
    throw new ApiError("Unexpected null data in response");
  }

  return envelope.data;
}

// Variant that returns the full envelope (for accessing meta)
export async function apiCallWithMeta<T>(
  path: string,
  options?: RequestInit
): Promise<APIResponse<T>> {
  const url = `${BASE_URL}${path}`;

  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  }

  return res.json();
}
```

---

## Appendix: Quick Reference

### All Endpoints at a Glance

| Method | Path | Body | Returns | Timing |
|---|---|---|---|---|
| GET | `/health` | — | `{ status: "ok" }` (no envelope) | <50ms |
| POST | `/api/domains` | `DomainCreateRequest` | `APIResponse<DomainResponse>` | <200ms |
| GET | `/api/domains/{domain}/health` | — | `APIResponse<DnsCheckResponse>` | 3–15s |
| GET | `/api/domains/{domain}/health/history` | — | `APIResponse<DnsCheckHistoryItem[]>` | <500ms |
| POST | `/api/diagnostics/{domain}` | `DiagnosticRequest` | `APIResponse<{ task_id, status }>` | <500ms |
| GET | `/api/diagnostics/{domain}/latest` | — | `APIResponse<DiagnosticSummaryResponse>` | <500ms |
| WS | `/ws/diagnostic/{task_id}` | — | `DiagnosticProgress` messages | 30s–5min |
| POST | `/api/dmarc-reports/upload?domain_id=UUID` | `multipart/form-data` (file) | `APIResponse<DmarcUploadResponse>` | <2s |
| GET | `/api/dmarc-reports/{domain_id}/summary?days=30` | — | `APIResponse<DmarcSummaryResponse>` | <500ms |

### Critical Reminders

1. **Always register a domain** (`POST /api/domains`) before calling any domain-specific endpoint.
2. **"Already exists" is not an error** — handle it gracefully and proceed.
3. **No `GET /api/domains` list endpoint** — use localStorage.
4. **No detailed LLM findings retrieval** — only numeric scores + factors summary available via API.
5. **WebSocket messages use `step` field for terminal detection**, not `status`. Check `step === "completed"` or `step === "failed"`.
6. **DMARC upload requires `domain_id` (UUID)** as a query parameter, not the domain string.
7. **DNS health checks take 3–15 seconds** — always show loading UI.
8. **File upload must NOT set Content-Type header** — let the browser set the multipart boundary.
