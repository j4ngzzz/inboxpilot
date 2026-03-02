# Skill: SpamAssassin Spam Scorer

## What This Builds
`app/services/spam_scorer.py` — scores email content against SpamAssassin, returns score + triggered rules.

## Setup
SpamAssassin runs as a Docker sidecar. Add to docker-compose.yml:
```yaml
spamassassin:
  image: instantlinux/spamassassin:latest
  ports:
    - "783:783"
```

## Library
- `aiospamc` (pip install aiospamc) — async SpamAssassin client, production-grade

## Implementation

```python
import aiospamc

async def check_spam_score(email_content: bytes) -> dict:
    response = await aiospamc.check(email_content, host='spamassassin', port=783)
    score = response.headers.spam.score
    threshold = response.headers.spam.threshold
    
    # Parse individual rules from report
    report_response = await aiospamc.report(email_content, host='spamassassin', port=783)
    rules = parse_rules(report_response.body.decode())
    
    return {
        'score': score,
        'threshold': threshold,
        'is_spam': score >= threshold,
        'rules': rules
    }

def parse_rules(report_text: str) -> list[dict]:
    import re
    rules = []
    for line in report_text.split('\n'):
        match = re.match(r'\s*(-?\d+\.?\d*)\s+(\S+)\s+(.*)', line)
        if match:
            rules.append({
                'score': float(match.group(1)),
                'rule': match.group(2),
                'description': match.group(3).strip()
            })
    return rules
```

## Key Rules to Surface
- SPF_FAIL (+0.9), SPF_SOFTFAIL (+0.7)
- DKIM_VALID_AU (-0.1) — good signal
- BAYES_99 (+3.5) — content looks spammy
- MIME_HTML_ONLY (+0.1) — missing plaintext part
- RCVD_IN_SBL (varies) — sender IP on Spamhaus

Default threshold: 5.0. Many providers use 3.0.

## Test Requirements
- Mock aiospamc responses
- Test rule parsing from report text
- Test score threshold logic
