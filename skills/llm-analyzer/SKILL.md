# Skill: LLM Diagnostic Analyzer

## What This Builds
`app/services/llm_analyzer.py` — takes structured diagnostic JSON from all other services, sends to Claude API, returns validated DiagnosticReport.

## Library
- `anthropic` (pip install anthropic) — official Anthropic Python SDK

## Implementation

1. **Core analysis function**
```python
import anthropic
from app.schemas.diagnostics import DiagnosticReport
import json

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env

SYSTEM_PROMPT = """You are an expert email deliverability analyst. Analyze the JSON diagnostic data and produce actionable recommendations.

## Severity Classification
- CRITICAL: SPF fail + DMARC reject, listed on Spamhaus/Barracuda, SpamAssassin >5.0
- HIGH: DKIM not configured, DMARC policy=none, 2+ blacklist listings
- MEDIUM: SPF softfail, relaxed alignment, SpamAssassin 2.0-5.0
- LOW: Missing optional records, minor content triggers

## Scoring
- Start at 100, deduct based on findings
- CRITICAL finding: -30 each
- HIGH: -20 each
- MEDIUM: -10 each
- LOW: -5 each
- Minimum score: 0

Respond ONLY with valid JSON matching this schema, no markdown or preamble:
{
  "overall_health_score": 0-100,
  "summary": "Plain-English paragraph explaining the domain's deliverability posture",
  "findings": [{"area": "SPF|DKIM|DMARC|Blacklist|Content|Infrastructure", "severity": "CRITICAL|HIGH|MEDIUM|LOW", "finding": "...", "impact": "...", "recommendation": "...", "technical_details": "..."}],
  "priority_actions": ["Top 3 actions ordered by impact"]
}"""

async def analyze_diagnostic(diagnostic_data: dict) -> DiagnosticReport:
    message = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=2000,
        messages=[
            {"role": "user", "content": json.dumps(diagnostic_data)}
        ],
        system=SYSTEM_PROMPT,
    )
    raw = message.content[0].text
    # Strip any accidental markdown fencing
    clean = raw.replace("```json", "").replace("```", "").strip()
    return DiagnosticReport.model_validate_json(clean)
```

2. **Input:** The diagnostic JSON schema is defined in `docs/schemas.md` under "LLM Diagnostic Input Schema". Assemble this from dns_checks + blacklist_checks + inbox_placement + spam_analysis results.

3. **Output:** Pydantic-validated `DiagnosticReport` with `Finding` objects. Schema in `docs/schemas.md`.

4. **Error handling:**
   - Wrap in try/except for `anthropic.APIError`, `json.JSONDecodeError`, `pydantic.ValidationError`
   - On validation failure: retry once with a correction prompt
   - On API error: return a fallback report with findings from deterministic data only

5. **Cost control:** claude-sonnet-4-5-20250929 at ~$3/M input + $15/M output tokens. Each diagnostic analysis is ~1K input tokens + ~500 output tokens ≈ $0.01/analysis. At 1000 analyses/month = ~$10/month. Negligible.

## Test Requirements
- Mock anthropic.Anthropic().messages.create
- Test valid JSON parsing into DiagnosticReport
- Test malformed LLM output handling (retry logic)
- Test fallback when API is unavailable
