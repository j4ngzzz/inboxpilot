# Skill: DMARC Report Parser

## What This Builds
`app/services/dmarc_parser.py` — ingests DMARC aggregate XML reports, extracts diagnostic data, stores in DB.

## Library
- `parsedmarc` (pip install parsedmarc) — Apache-2.0, parses aggregate + forensic reports

## Implementation

1. **Parse from uploaded file (.xml, .gz, .zip)**
```python
import parsedmarc

# Set offline=True to skip reverse DNS/GeoIP lookups (much faster)
report = parsedmarc.parse_aggregate_report_file("report.xml.gz", offline=True)
```

2. **Parse from XML string (API upload)**
```python
report = parsedmarc.parse_aggregate_report_xml(xml_string, offline=True)
```

3. **Output structure** — the report dict contains:
```
report_metadata: {org_name, report_id, begin_date, end_date}
policy_published: {domain, adkim, aspf, p, sp, pct}
records: [{
  source: {ip_address, country, reverse_dns, base_domain},
  count: int,
  alignment: {spf: bool, dkim: bool, dmarc: bool},
  policy_evaluated: {disposition, dkim, spf, policy_override_reasons},
  identifiers: {header_from, envelope_from},
  auth_results: {
    dkim: [{domain, selector, result}],
    spf: [{domain, scope, result}]
  }
}]
```

4. **Key fields for diagnostics:**
   - `source.ip_address` — unauthorized senders appear here
   - `count` — volume (prioritize high-volume failures)
   - `policy_evaluated.disposition` — none/quarantine/reject
   - `alignment.spf`, `alignment.dkim` — DMARC-level pass/fail
   - `auth_results` — raw SPF/DKIM results

5. **Storage mapping:** Each XML report → one `dmarc_reports` row + N `dmarc_report_records` rows (one per source IP record).

6. **DMARC report ingestion via IMAP** (optional, for automatic collection):
```python
from parsedmarc.mail import IMAPConnection
conn = IMAPConnection(host="imap.example.com", user="...", password="...")
results = parsedmarc.get_dmarc_reports_from_mailbox(
    connection=conn, reports_folder="INBOX",
    archive_folder="Archive", delete=False, offline=True
)
```

## API Endpoint
- POST /api/dmarc-reports/upload — accepts .xml, .gz, .zip files
- Parse, validate, store, return summary
- GET /api/dmarc-reports/{domain_id}/summary — aggregate stats over time period

## Test Requirements
- Include a sample DMARC XML file in tests/fixtures/
- Test .xml, .gz, .zip parsing
- Test record extraction and DB mapping
- Test summary aggregation (pass_rate calculation)
