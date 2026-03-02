# Skill: DNS Authentication Checker

## What This Builds
`app/services/dns_checker.py` — validates SPF, DKIM, DMARC, MX, rDNS, and DNSSEC for a given domain. Returns structured results matching the `dns_checks` database model.

## Libraries
- `checkdmarc` (pip install checkdmarc) — the primary tool. One call validates SPF+DKIM+DMARC+MX+DNSSEC+STARTTLS. Use `checkdmarc.check_domains(["example.com"])` and `checkdmarc.results_to_json()`.
- `dnspython` (pip install dnspython) — fallback for granular queries. Use `dns.resolver.resolve(domain, 'TXT')` for individual record lookups.

## Implementation Steps

1. **Primary path: use checkdmarc**
```python
import checkdmarc
results = checkdmarc.check_domains(domains=["example.com"], skip_tls=False, timeout=5.0)
json_output = checkdmarc.results_to_json(results)
```
This returns: ns, mx (with TLS/STARTTLS status), spf (record, validity, DNS lookup count vs RFC 7208 limit of 10, parsed mechanisms), dmarc (all tags including implicit defaults), dnssec.

2. **Individual lookups via dnspython (for custom DKIM selector scanning)**
```python
import dns.resolver
# SPF
answers = dns.resolver.resolve(domain, 'TXT')
spf = [r for rdata in answers for r in rdata.strings if b"v=spf1" in r]

# DKIM — must iterate common selectors
SELECTORS = ["google", "selector1", "selector2", "default", "s1", "s2", "k1", "dkim"]
for sel in SELECTORS:
    try:
        answers = dns.resolver.resolve(f"{sel}._domainkey.{domain}", 'TXT')
        # found
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        continue

# DMARC
answers = dns.resolver.resolve(f"_dmarc.{domain}", 'TXT')
```

3. **Scoring logic** — compute a 0-100 score per category:
   - SPF: 100 if valid with `-all`, 70 if `~all`, 30 if `?all`, 0 if missing/invalid
   - DKIM: 100 if ≥1 valid selector found, 0 if none
   - DMARC: 100 if `p=reject`, 70 if `p=quarantine`, 30 if `p=none`, 0 if missing
   - Deduct points: SPF >7 DNS lookups (-10 per excess), no rDNS (-20), no STARTTLS (-15)

4. **Error handling** — EVERY dns.resolver call must catch: `NXDOMAIN`, `NoAnswer`, `NoNameservers`, `Timeout`. Use 5s timeout default.

## Test Requirements
- Test with known-good domain (e.g. google.com — has SPF, DKIM, DMARC reject)
- Test with known-bad domain (construct mock DNS responses)
- Test timeout handling
- Test scoring edge cases
