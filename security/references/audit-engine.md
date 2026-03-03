# Audit Engine Reference
## Structured Code Audit | Scanning Workflows | Nuclei | ZAP | Trivy | Semgrep | Gitleaks

> **Load this when:** Conducting a full security audit, running penetration testing tools, reviewing code for vulnerabilities, or setting up CI/CD security scanning pipelines.

---

## 1. The Structured Security Audit Protocol

### Audit Intake Form (Fill Before Starting)
```
PROJECT: _______________________________________________
STACK: [ ] Node.js [ ] Python [ ] Next.js [ ] Other: ___
HOSTING: [ ] AWS [ ] GCP [ ] Azure [ ] Vercel [ ] Supabase [ ] Self-hosted
AI-GENERATED CODE: [ ] Yes (apply vibe-code bias) [ ] No [ ] Partial
AUTH SYSTEM: [ ] Custom [ ] Supabase Auth [ ] Auth0 [ ] Clerk [ ] Other: ___
DATABASE: [ ] PostgreSQL [ ] MySQL [ ] MongoDB [ ] Firebase [ ] Other: ___
SCOPE: [ ] Full app [ ] API only [ ] Auth flows [ ] Specific feature: ___
COMPLIANCE REQUIRED: [ ] SOC2 [ ] PCI [ ] HIPAA [ ] None
```

### Audit Phase 1: Reconnaissance (5-10 min)
```
1. Identify all entry points:
   - Public API endpoints (from OpenAPI spec, route files, or network scan)
   - Authentication boundaries (where does auth check happen?)
   - File upload endpoints
   - Webhook endpoints
   - Admin endpoints
   - Background jobs / cron / workers

2. Map data flows:
   - Where does user input enter the system?
   - Where does it get stored?
   - Where does it get displayed back?
   - Where does it get passed to external systems?

3. Identify trust boundaries:
   - User → Server (all input untrusted)
   - Server → Database
   - Server → External APIs
   - LLM → Tool execution (if AI app)
```

### Audit Phase 2: Vulnerability Scan (Systematic)

**Run against the TOP 10 ANTI-PATTERNS from SKILL.md in order:**

```
SCAN SEQUENCE:
  Step 1: AUTHENTICATION — Is it present on every route that needs it?
           grep -rn "authenticateToken\|requireAuth\|isAuthenticated" --include="*.ts" .
           Then manually verify every route has it
           
  Step 2: AUTHORIZATION — After auth, does it check OWNERSHIP?
           Look for: req.user.id === resource.userId patterns
           Red flag: authenticateToken present but no user ownership check
           
  Step 3: SECRETS EXPOSURE — Any NEXT_PUBLIC_ on sensitive vars?
           grep -rn "NEXT_PUBLIC_" .env* .env.local
           grep -rn "NEXT_PUBLIC_" --include="*.ts" --include="*.tsx" .
           
  Step 4: SECURITY HEADERS — CSP, HSTS, X-Frame-Options configured?
           Check next.config.js, nginx.conf, _headers file
           
  Step 5: SQL/NOSQL INJECTION — Template literals in queries?
           grep -rn "\`SELECT\|\`INSERT\|\`UPDATE\|\`DELETE" --include="*.ts" .
           grep -rn "queryRawUnsafe\|$where.*req\.\|eval(" --include="*.ts" .
           
  Step 6: CORS — origin: '*' with credentials?
           grep -rn "origin.*\*\|cors({" --include="*.ts" .
           
  Step 7: RLS — Supabase tables have RLS enabled?
           Check: SELECT schemaname, tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public';
           
  Step 8: JWT — Algorithm specified? Hardcoded secret?
           grep -rn "jwt.verify\|jwt.sign" --include="*.ts" .
           grep -rn "algorithms\|RS256\|HS256" --include="*.ts" .
           
  Step 9: RATE LIMITING — Auth endpoints protected?
           grep -rn "ratelimit\|rate-limit\|rateLimiter" --include="*.ts" .
           Check: /login, /register, /forgot-password, /api/auth
           
  Step 10: SSRF — User-supplied URLs fetched without validation?
            grep -rn "fetch(req\.\|axios.get(req\.\|fetch(url" --include="*.ts" .
```

### Audit Phase 3: Output Format

**MANDATORY FINDING FORMAT (machine-readable):**
```
┌─────────────────────────────────────────────────────────────────┐
│ [CRITICAL] Missing Row Level Security on 'orders' Table         │
│ ATT&CK: T1530 (Data from Cloud Storage) | OWASP: API1, A01     │
├─────────────────────────────────────────────────────────────────┤
│ LOCATION:  Supabase / orders table (database layer)             │
│ IMPACT:    Any authenticated user can read all other users'     │
│            orders including PII and payment details. Service    │
│            role key is also present in client bundle.           │
│ EVIDENCE:  SQL: SELECT schemaname, tablename, rowsecurity        │
│            FROM pg_tables WHERE tablename = 'orders';           │
│            → rowsecurity: false                                  │
├─────────────────────────────────────────────────────────────────┤
│ FIX:       ALTER TABLE orders ENABLE ROW LEVEL SECURITY;        │
│            CREATE POLICY "Users own their orders"               │
│            ON orders FOR ALL TO authenticated                   │
│            USING ((SELECT auth.uid()) = user_id);               │
│                                                                  │
│ VERIFY:    Run as authenticated user: SELECT * FROM orders;     │
│            → Should only return records where user_id matches   │
│            → Test with different user token: should return []   │
└─────────────────────────────────────────────────────────────────┘
BUSINESS IMPACT: Exposed customer PII, potential GDPR/CCPA violation.
                 Similar to CVE-2025-48757 (Lovable/Supabase, 170+ apps).
CHAIN: Auth bypass → full orders table read → customer PII exfil → extortion.
CONFIDENCE: Confirmed (directly tested via database query)
```

---

## 2. Penetration Testing Tool Workflows

### Nuclei — Template-Based Vulnerability Scanner

```bash
# Install and update
brew install nuclei && nuclei -update-templates

# OWASP Top 10 scan
nuclei -u https://your-app.example.com -tags owasp-top10

# Critical/high severity only (good for CI/CD gates)
nuclei -u https://your-app.example.com -severity critical,high

# Common misconfigurations (headers, exposed files, debug endpoints)
nuclei -u https://your-app.example.com -tags misconfig,exposure,config

# API-specific scanning (with auth token)
nuclei -u https://api.example.com/v1 \
  -header "Authorization: Bearer $JWT_TOKEN" \
  -tags api,authentication,authorization

# CI/CD integration (exit code 1 on findings)
nuclei -u https://staging.example.com -severity critical,high -exit-on-err -o nuclei-report.json

# Scan multiple targets from file
nuclei -list targets.txt -tags owasp-top10 -o full-report.json
```

**Custom Nuclei template — detect exposed admin panels:**
```yaml
id: custom-admin-panel-detection
info:
  name: Admin Panel Detection
  author: security-team
  severity: medium
  tags: misconfig,admin,exposure
  
http:
  - method: GET
    path:
      - "{{BaseURL}}/admin"
      - "{{BaseURL}}/admin/login"
      - "{{BaseURL}}/dashboard/admin"
      - "{{BaseURL}}/_next/admin"
      - "{{BaseURL}}/wp-admin"
    
    matchers-condition: and
    matchers:
      - type: word
        words: ["admin", "login", "password", "dashboard"]
        condition: or
        part: body
      - type: status
        status: [200, 302]
```

**Custom template — detect exposed .env files:**
```yaml
id: exposed-env-file
info:
  name: Exposed .env File
  severity: critical
  tags: exposure,config,secrets

http:
  - method: GET
    path:
      - "{{BaseURL}}/.env"
      - "{{BaseURL}}/.env.local"
      - "{{BaseURL}}/.env.production"
    
    matchers-condition: and
    matchers:
      - type: word
        words: ["DB_PASSWORD", "API_KEY", "SECRET", "DATABASE_URL"]
        part: body
      - type: status
        status: [200]
```

---

### OWASP ZAP — Automated Web Application Scanner

```bash
# Baseline scan (passive, ~1 min, good for CI/CD)
docker run -v $(pwd):/zap/wrk/:rw -t zaproxy/zap-stable \
  zap-baseline.py -t https://your-app.example.com -r report.html

# Full scan (spider + active scan — more comprehensive, longer)
docker run -v $(pwd):/zap/wrk/:rw -t zaproxy/zap-stable \
  zap-full-scan.py -t https://your-app.example.com -r full-report.html

# API scan (OpenAPI/Swagger spec)
docker run -v $(pwd):/zap/wrk/:rw -t zaproxy/zap-stable \
  zap-api-scan.py \
  -t https://your-app.example.com/openapi.json \
  -f openapi \
  -r api-report.html \
  -z "-config globalexcludeurl.url_list.url\(0\).regex=.*(logout).*"

# With authentication (session cookie)
docker run -v $(pwd):/zap/wrk/:rw -t zaproxy/zap-stable \
  zap-baseline.py \
  -t https://your-app.example.com \
  -r report.html \
  -z "-config replacer.full_list(0).description=auth \
      -config replacer.full_list(0).enabled=true \
      -config replacer.full_list(0).matchtype=REQ_HEADER \
      -config replacer.full_list(0).matchstr=Authorization \
      -config replacer.full_list(0).replacement=Bearer\ $JWT_TOKEN"
```

---

### Trivy — Container, Code & IaC Scanner

```bash
# All-in-one filesystem scan (vulnerabilities + secrets + misconfigs)
trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL .

# Container image scan (fail CI/CD on critical)
trivy image --severity CRITICAL --exit-code 1 myapp:latest

# IaC scan (Terraform, Kubernetes, Dockerfile)
trivy config --severity HIGH,CRITICAL ./terraform/
trivy config --severity HIGH,CRITICAL ./k8s/

# Generate SBOM (Software Bill of Materials)
trivy image --format cyclonedx --output sbom.json myapp:latest

# CI/CD integration with SARIF output (GitHub Code Scanning compatible)
trivy fs --format sarif --output trivy-results.sarif .

# Scan specific secret patterns
trivy fs --scanners secret \
  --secret-config custom-secret-rules.yaml \
  --severity HIGH,CRITICAL .
```

---

### Semgrep — Code-Level SAST

```bash
# OWASP Top 10 + secrets + security audit (combined)
semgrep --config p/owasp-top-ten --config p/secrets --config p/security-audit .

# Node.js / TypeScript security
semgrep --config p/nodejs --config p/typescript .

# Python security
semgrep --config p/python --config p/django --config p/flask .

# React / Next.js
semgrep --config p/react --config p/nextjs .

# Custom rules (YAML file)
semgrep --config custom-rules.yaml .

# CI/CD (fail on error severity)
semgrep --config p/owasp-top-ten --error .
```

**Custom Semgrep rule — SQL injection detection:**
```yaml
rules:
  - id: node-sql-injection-template-literal
    patterns:
      - pattern-either:
          - pattern: $DB.query(`...${$VAR}...`)
          - pattern: $DB.query("..." + $VAR + "...")
          - pattern: $DB.query($STR.format($VAR))
    message: "SQL Injection: Use parameterized queries. OWASP A03, ATT&CK T1190"
    languages: [javascript, typescript]
    severity: ERROR
    
  - id: next-public-secret
    patterns:
      - pattern-regex: 'NEXT_PUBLIC_(?:SECRET|KEY|PASSWORD|TOKEN|PRIVATE)'
    message: "Exposed secret via NEXT_PUBLIC_ prefix — will be inlined into JS bundle"
    languages: [javascript, typescript]
    severity: ERROR
    
  - id: hardcoded-jwt-secret
    patterns:
      - pattern: jwt.sign($PAYLOAD, "$SECRET", ...)
      - pattern: jwt.verify($TOKEN, "$SECRET", ...)
    message: "Hardcoded JWT secret. Use: process.env.JWT_SECRET"
    languages: [javascript, typescript]
    severity: ERROR
```

---

### Gitleaks + TruffleHog — Secrets Scanning

```bash
# Gitleaks: scan full git history (fast, pattern-based)
gitleaks git -v .
gitleaks detect --source . -v  # Staged files only

# TruffleHog: verify secrets are live (reduces false positives, slower)
trufflehog git https://github.com/your-org/your-repo.git --only-verified
trufflehog filesystem . --only-verified

# Scan specific branch range
gitleaks git --log-opts="main..feature/new-auth" .

# Pre-commit hook (.pre-commit-config.yaml)
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.24.2
    hooks:
      - id: gitleaks
```

**Gitleaks vs. TruffleHog:**
| Tool | Speed | Detection | Best Use |
|------|-------|-----------|---------|
| Gitleaks | Fast | 160+ regex patterns | Pre-commit hook, developer workstation |
| TruffleHog | Slower | 800+ detectors + live verification | CI/CD, reduces false positives |

---

## 3. CI/CD Security Pipeline (Complete)

```yaml
# .github/workflows/security.yml
name: Security Scan

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  sast:
    name: Static Analysis
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0  # Full history for secrets scanning
      
      - name: Semgrep SAST
        uses: returntocorp/semgrep-action@v1
        with:
          config: >-
            p/owasp-top-ten
            p/secrets
            p/security-audit
      
      - name: Gitleaks secrets scan
        uses: gitleaks/gitleaks-action@v2
      
      - name: Trivy filesystem scan
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          scanners: 'vuln,secret,misconfig'
          severity: 'HIGH,CRITICAL'
          exit-code: '1'
      
      - name: npm audit
        run: npm audit --audit-level=high
      
      - name: Socket.dev supply chain check
        run: npx socket scan .

  dast:
    name: Dynamic Analysis (Staging Only)
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - name: ZAP Baseline Scan
        uses: zaproxy/action-baseline@v0.9.0
        with:
          target: 'https://staging.your-app.com'
          rules_file_name: '.zap/rules.tsv'
          issue_title: 'ZAP Scan Report'
```

---

## 4. Quick Audit Commands (Copy-Paste)

```bash
# ==========================================
# SECRETS EXPOSURE AUDIT
# ==========================================
# Find NEXT_PUBLIC_ on potentially sensitive vars
grep -rn "NEXT_PUBLIC_" . --include="*.env*" --include="*.ts" --include="*.tsx" | \
  grep -iE "secret|key|password|token|private|database|stripe|openai"

# Find hardcoded secrets patterns
grep -rn -iE "sk_live_|sk_test_|AKIA[0-9A-Z]{16}|ghp_|eyJhbGciOiJIUzI1NiJ9" \
  --include="*.ts" --include="*.tsx" --include="*.js" .

# ==========================================
# AUTH AUDIT
# ==========================================
# Find routes WITHOUT auth middleware
grep -rn "app\.\(get\|post\|put\|delete\|patch\)" --include="*.ts" . | \
  grep -v "authenticateToken\|requireAuth\|isAuthenticated\|protect"

# ==========================================
# SQL INJECTION AUDIT
# ==========================================
grep -rn "query(\`\|query(\"" --include="*.ts" . | grep '\${'

# ==========================================
# DEPENDENCY AUDIT
# ==========================================
npm audit --json | jq '.vulnerabilities | to_entries[] | select(.value.severity=="critical") | .key'

# ==========================================
# SECURITY HEADERS CHECK (live site)
# ==========================================
curl -I https://your-app.com | grep -iE "content-security-policy|strict-transport|x-frame|x-content-type"
```
