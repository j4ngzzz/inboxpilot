# Skill: Blacklist/DNSBL Monitor

## What This Builds
`app/services/blacklist_checker.py` — queries DNS-based blacklists for IP addresses and domains.

## Libraries
- `pydnsbl` (pip install pydnsbl) — async bulk checker, MIT license, checks 50+ lists in <1 second

## Implementation

1. **Primary: pydnsbl**
```python
import pydnsbl

ip_checker = pydnsbl.DNSBLIpChecker()
result = ip_checker.check('68.128.212.240')

result.blacklisted      # True/False
result.detected_by      # {'zen.spamhaus.org': ['spam'], ...}
result.categories        # {'spam'}
result.failed_providers  # providers that timed out

# Domain checking
domain_checker = pydnsbl.DNSBLDomainChecker()
result = domain_checker.check('suspicious-domain.xyz')
```

2. **Manual DNSBL query (for custom list selection)**
```python
import dns.resolver

def check_dnsbl(ip: str, dnsbl: str) -> dict | None:
    reversed_ip = '.'.join(reversed(ip.split('.')))
    query = f"{reversed_ip}.{dnsbl}"
    try:
        answers = dns.resolver.resolve(query, 'A')
        codes = [str(r) for r in answers]
        # 127.255.255.252-255 are ERROR codes, not listings
        if any(c.startswith('127.255.255') for c in codes):
            return None
        return {'listed': True, 'return_codes': codes, 'dnsbl': dnsbl}
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return None  # Not listed
```

3. **Spamhaus return codes** (most important DNSBL):
   - 127.0.0.2 = SBL (verified spam source) — CRITICAL
   - 127.0.0.3 = CSS (automated SBL) — CRITICAL
   - 127.0.0.4-7 = XBL (compromised hosts) — HIGH
   - 127.0.0.9 = DROP (hijacked netblocks) — CRITICAL
   - 127.0.0.10-11 = PBL (dynamic/residential IPs) — MEDIUM

4. **Spamhaus caveat:** Blocks queries from public resolvers (8.8.8.8, 1.1.1.1). Must use local resolver or paid DQS subscription. For MVP, fall back to other DNSBLs if Spamhaus returns error codes.

## DNSBLs to Check (ordered by impact)
Tier 1: zen.spamhaus.org, b.barracudacentral.org, bl.spamcop.net
Tier 2: dnsbl.sorbs.net, dnsbl-1.uceprotect.net, psbl.surriel.com
Tier 3 (domain): dbl.spamhaus.org, multi.surbl.org

## Test Requirements
- Mock DNS responses for listed/unlisted/timeout
- Test Spamhaus error code filtering (127.255.255.x)
- Test pydnsbl integration with mock providers
