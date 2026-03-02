# Data Schemas: InboxPilot

## Database Models (SQLModel)

### domains
- id: UUID (PK)
- domain: str (unique, indexed)
- user_id: UUID (indexed)
- sending_ips: list[str] (ARRAY)
- dkim_selectors: list[str] (default: ["google", "selector1", "selector2"])
- monitoring_enabled: bool (default: True)
- created_at: datetime

### dns_checks
- id: UUID (PK)
- domain_id: UUID (FK→domains, indexed)
- checked_at: datetime (indexed)
- spf_record: str | None
- spf_valid: bool
- spf_dns_lookups: int (RFC 7208 limit = 10)
- spf_warnings: list[str]
- dkim_records: dict (e.g. {"google": "v=DKIM1; k=rsa; ..."})
- dkim_valid: bool
- dmarc_record: str | None
- dmarc_valid: bool
- dmarc_policy: str | None ("none" | "quarantine" | "reject")
- dmarc_subdomain_policy: str | None
- dmarc_pct: int (default 100)
- dmarc_rua: str | None
- mx_hosts: list[dict] (e.g. [{"preference": 10, "hostname": "...", "tls": true}])
- has_starttls: bool
- reverse_dns_valid: bool
- dnssec_enabled: bool

### inbox_placement_tests
- id: UUID (PK)
- domain_id: UUID (FK→domains, indexed)
- test_id: str (unique tracking ID, indexed)
- subject: str
- from_address: str
- status: str ("pending" | "running" | "completed" | "failed")
- started_at: datetime
- completed_at: datetime | None
- total_seeds: int
- inbox_count: int
- spam_count: int
- missing_count: int
- inbox_rate: float
- spam_rate: float

### inbox_placement_results
- id: UUID (PK)
- test_id: UUID (FK→inbox_placement_tests, indexed)
- seed_email: str
- provider: str ("gmail" | "outlook" | "yahoo" | "aol")
- placement: str ("inbox" | "spam" | "promotions" | "missing")
- folder: str | None
- latency_seconds: float | None
- checked_at: datetime

### dmarc_reports
- id: UUID (PK)
- domain_id: UUID (FK→domains, indexed)
- report_id: str (external, indexed)
- org_name: str
- begin_date: datetime
- end_date: datetime
- policy_domain: str
- policy_published: str ("none" | "quarantine" | "reject")
- total_messages: int
- pass_count: int
- fail_count: int
- ingested_at: datetime

### dmarc_report_records
- id: UUID (PK)
- report_id: UUID (FK→dmarc_reports, indexed)
- source_ip: str (indexed)
- count: int
- disposition: str
- dkim_aligned: bool
- spf_aligned: bool
- dkim_result: str
- spf_result: str
- header_from: str
- envelope_from: str | None
- reverse_dns: str | None
- country: str | None

### blacklist_checks
- id: UUID (PK)
- domain_id: UUID (FK→domains, indexed)
- ip_address: str (indexed)
- checked_at: datetime (indexed)
- total_lists_checked: int
- listed_count: int
- listings: list[dict] (e.g. [{"dnsbl": "zen.spamhaus.org", "return_codes": [...]}])
- clean: bool

### health_scores
- id: UUID (PK)
- domain_id: UUID (FK→domains, indexed)
- calculated_at: datetime (indexed)
- overall_score: int (0-100)
- spf_score: int (0-100)
- dkim_score: int (0-100)
- dmarc_score: int (0-100)
- blacklist_score: int (0-100)
- inbox_placement_score: int | None (0-100)
- spam_score: float | None
- factors: dict

---

## LLM Diagnostic Input Schema (JSON sent to Claude API)

```json
{
  "domain": "example.com",
  "checked_at": "2026-03-02T14:30:00Z",
  "authentication": {
    "spf": {
      "status": "pass|fail|missing",
      "record": "v=spf1 ...",
      "dns_lookups": 4,
      "mechanism": "softfail|fail|pass",
      "warnings": ["Using ~all instead of -all"]
    },
    "dkim": {
      "status": "pass|fail|missing",
      "selectors_found": ["google"],
      "key_size": 2048,
      "algorithm": "rsa-sha256"
    },
    "dmarc": {
      "status": "pass|fail|missing",
      "record": "v=DMARC1; p=none; ...",
      "policy": "none|quarantine|reject",
      "subdomain_policy": "none|quarantine|reject",
      "pct": 100,
      "alignment_dkim": "relaxed|strict",
      "alignment_spf": "relaxed|strict",
      "rua_configured": true,
      "ruf_configured": false
    }
  },
  "infrastructure": {
    "mx_records": [{"preference": 10, "host": "...", "tls": true}],
    "reverse_dns": "pass|fail",
    "has_starttls": true,
    "dnssec": false,
    "sending_ips": ["203.0.113.1"]
  },
  "blacklists": {
    "total_checked": 9,
    "listed_on": [{"list": "bl.spamcop.net", "return_code": "127.0.0.2", "reason": "..."}],
    "clean_count": 8
  },
  "inbox_placement": {
    "test_date": "2026-03-01",
    "inbox_rate": 75.0,
    "spam_rate": 12.5,
    "missing_rate": 12.5,
    "by_provider": {
      "gmail": {"placement": "spam", "latency_seconds": 4.2},
      "outlook": {"placement": "inbox", "latency_seconds": 2.1}
    }
  },
  "spam_analysis": {
    "spamassassin_score": 3.2,
    "threshold": 5.0,
    "is_spam": false,
    "top_rules": [{"rule": "SPF_SOFTFAIL", "score": 0.7, "description": "..."}]
  },
  "dmarc_report_summary": {
    "period": "last_30_days",
    "total_messages": 45200,
    "pass_rate": 94.2,
    "top_unauthorized_sources": [
      {"ip": "198.51.100.5", "count": 2340, "reverse_dns": "unknown", "spf": "fail", "dkim": "fail"}
    ]
  }
}
```

## LLM Diagnostic Output Schema (Pydantic model)

```python
class Finding(BaseModel):
    area: Literal["SPF", "DKIM", "DMARC", "Blacklist", "Content", "Infrastructure"]
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    finding: str
    impact: str
    recommendation: str
    technical_details: str

class DiagnosticReport(BaseModel):
    overall_health_score: int  # 0-100
    summary: str               # Plain-English paragraph
    findings: list[Finding]
    priority_actions: list[str] # Top 3 actions ordered by impact
```

## LLM System Prompt

```
You are an expert email deliverability analyst. Analyze the JSON diagnostic data and produce actionable recommendations.

## Severity Classification
- CRITICAL: SPF fail + DMARC reject, listed on Spamhaus/Barracuda, SpamAssassin >5.0
- HIGH: DKIM not configured, DMARC policy=none, 2+ blacklist listings
- MEDIUM: SPF softfail, relaxed alignment, SpamAssassin 2.0-5.0
- LOW: Missing optional records, minor content triggers

Respond ONLY with valid JSON matching the DiagnosticReport schema. No markdown, no preamble.
```

## API Response Envelope

```python
class APIResponse(BaseModel, Generic[T]):
    data: T | None = None
    error: str | None = None
    meta: dict | None = None  # pagination, timing, etc.
```
