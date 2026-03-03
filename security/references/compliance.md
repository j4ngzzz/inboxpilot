# Compliance & Governance Reference
## NIST CSF 2.0 | CIS Controls v8 | SOC 2 Type II | PCI DSS v4 | Zero Trust Maturity

> **Load this when:** Conducting compliance gap analysis, building security programs, mapping controls to frameworks, preparing for audits, or implementing Zero Trust architecture.

---

## 1. NIST Cybersecurity Framework 2.0 (CSF 2.0)

Released February 2024. Major additions: **GOVERN function** (new, 6th function) and expanded supply chain guidance.

### The Six Functions

| Function | Core Question | Key Categories |
|----------|-------------|----------------|
| **GOVERN** *(New in 2.0)* | Is security a business priority with clear ownership? | Organizational Context, Risk Management Strategy, Supply Chain Risk |
| **IDENTIFY** | What do we need to protect? | Asset Management, Business Environment, Risk Assessment |
| **PROTECT** | How do we protect it? | IAM, Awareness Training, Data Security, Platform Security |
| **DETECT** | How do we find threats? | Continuous Monitoring, Adverse Event Analysis |
| **RESPOND** | What do we do when attacked? | Incident Management, Mitigation, Reporting |
| **RECOVER** | How do we restore operations? | Incident Recovery, Communication |

### CSF 2.0 Implementation Tiers (Maturity Model)

| Tier | Name | Description | Target For |
|------|------|-------------|-----------|
| 1 | **Partial** | Ad hoc, reactive | Acceptable only for non-critical side projects |
| 2 | **Risk Informed** | Practices established but not org-wide | Small teams, startups |
| 3 | **Repeatable** | Formally documented, consistently applied | SMB, pre-Series B |
| 4 | **Adaptive** | Continuously improved, threat-informed | Enterprise, regulated |

### Minimum Viable Security Program (CSF 2.0 / Tier 2)
```
GOVERN:
  □ Security policy documented (even one page)
  □ Security ownership assigned (someone is responsible)
  □ Vendor/third-party security review process exists
  □ Incident response roles defined

IDENTIFY:
  □ Asset inventory: all systems, APIs, data stores catalogued
  □ Data classification: what's sensitive, where does it live
  □ Annual risk assessment documented

PROTECT:
  □ MFA enforced for all users (especially admin)
  □ Least privilege IAM implemented
  □ Secrets managed (not hardcoded, not in .env committed to git)
  □ Encryption in transit (TLS 1.2+) and at rest
  □ Automated patching or patch process < 30 days for critical

DETECT:
  □ Security event logging enabled (auth, authz, admin actions)
  □ Log retention ≥ 90 days
  □ Alerting on critical events (failed logins, privilege escalation)

RESPOND:
  □ Incident response plan exists (even basic runbook)
  □ Security contacts documented
  □ Breach notification process defined

RECOVER:
  □ Backups exist and restoration tested
  □ RTO/RPO defined for critical systems
```

---

## 2. CIS Controls v8 — Implementation Groups

### IG1 (Basic Cyber Hygiene — Minimum for ALL Organizations)
The 56 Safeguards in IG1 protect against the most common attacks affecting small organizations.

| Control | Safeguard | Priority |
|---------|-----------|---------|
| CIS 1: Inventory | Maintain inventory of all enterprise assets | P1 |
| CIS 2: Software Inventory | Maintain inventory of authorized software | P1 |
| CIS 3: Data Protection | Establish and maintain data management process | P1 |
| CIS 4: Secure Config | Establish secure configs for enterprise assets | P1 |
| CIS 5: Account Management | Use unique accounts, disable default | P1 |
| CIS 6: Access Control | Least privilege, MFA for remote access | P1 |
| CIS 11: Data Recovery | Automated backups, tested quarterly | P1 |
| CIS 14: Security Awareness | Annual security training | P2 |

### IG2 (Adds for Organizations with Sensitive Data)
Key additions over IG1:
- Vulnerability management program (scan within 30 days of patch release)
- Web application firewall deployment
- Email and web browser protections
- Log management and SIEM
- Penetration testing annually

### IG3 (Enterprise / Regulated)
Key additions over IG2:
- Continuous vulnerability assessment and remediation
- Application security testing (DAST + SAST in CI/CD)
- Incident response capability with dedicated team
- Red team exercises
- Advanced endpoint detection (EDR)

---

## 3. SOC 2 Type II — Developer Guide

### The Five Trust Service Criteria

| Criterion | Abbreviation | What It Covers |
|-----------|-------------|----------------|
| Security | CC | Logical access, encryption, monitoring, incident response |
| Availability | A | System uptime, performance monitoring, disaster recovery |
| Confidentiality | C | Data classification, encryption, access controls |
| Processing Integrity | PI | Complete, accurate, authorized processing |
| Privacy | P | Personal information collection, use, retention, disclosure |

**Most SaaS companies pursue Security (CC) only for initial SOC 2.**

### SOC 2 Common Criteria — What Auditors Check (Security)

```
LOGICAL ACCESS CONTROLS (CC6):
  □ Unique user accounts (no shared accounts)
  □ MFA for all users accessing production
  □ Access provisioning/deprovisioning documented process
  □ Access reviews quarterly (who has access to what?)
  □ Privileged access (admin) more tightly controlled
  □ Vendor/third-party access logged and reviewed

CHANGE MANAGEMENT (CC8):
  □ All changes go through code review (no direct-to-prod)
  □ Change tickets/PRs document what changed and why
  □ Separation of duties: developers can't approve their own changes to prod
  □ Emergency change process exists (with post-hoc review)

MONITORING AND ALERTING (CC7):
  □ Security events logged: auth, admin actions, errors
  □ Retention: 1 year minimum for SOC 2
  □ Alerting on anomalies (failed logins, unusual data access)
  □ Regular log review documented

INCIDENT RESPONSE (CC9):
  □ Incident response plan documented
  □ Incidents tracked in ticketing system
  □ Post-mortems conducted and documented
  □ Notification process for customers documented

VENDOR MANAGEMENT (CC9):
  □ Critical vendors/subprocessors inventoried
  □ Vendor security assessments (questionnaire or SOC 2 review)
  □ DPAs in place with vendors who process personal data
```

### SOC 2 Evidence Collection Checklist
```
POLICIES (documented, approved, reviewed annually):
  □ Information Security Policy
  □ Acceptable Use Policy  
  □ Access Control Policy
  □ Incident Response Policy
  □ Change Management Policy
  □ Vendor Management Policy

TECHNICAL EVIDENCE:
  □ MFA enabled screenshots/export (for all users)
  □ Access review logs (quarterly)
  □ Penetration test report (annual)
  □ Vulnerability scan results (monthly)
  □ Security training completion records
  □ Background check records (for personnel with production access)
  □ Backup test records

PROCESS EVIDENCE:
  □ Provisioning/deprovisioning tickets
  □ Change management tickets/PRs
  □ Incident response tickets
  □ Vendor assessment records
```

---

## 4. PCI DSS v4.0 — Key Changes and Developer Focus

PCI DSS v4.0 released March 2022. v3.2.1 retired March 31, 2024.
**All organizations storing, processing, or transmitting cardholder data.**

### Key v4.0 Changes Affecting Developers

```
1. CUSTOMIZED APPROACH (new):
   Organizations can now implement alternative controls if they meet the
   stated objective. Documented risk acceptance + compensating controls.

2. MULTI-FACTOR AUTHENTICATION (expanded):
   MFA now required for ALL access to the cardholder data environment (CDE),
   not just remote access. Affects internal admin tools.

3. PASSWORD REQUIREMENTS (updated):
   Minimum 12 characters (was 8). Passwords changed every 90 days still applies
   unless MFA is used (then no mandatory rotation).

4. E-COMMERCE / CLIENT-SIDE SECURITY (Requirements 6.4 + 11.6) NEW:
   All payment page scripts must be authorized and integrity-checked.
   Tamper detection on payment page HTTP headers.
   This directly addresses Magecart/skimming attacks.

5. VULNERABILITY MANAGEMENT:
   Internal vulnerability scans quarterly.
   External scans by PCI-approved ASV quarterly.
   Penetration testing annually (or after significant change).
   Critical vulnerabilities: remediate within 1 month.
```

### PCI DSS v4.0 Requirements Summary (Developer-Relevant)
```
Req 1-2:  Network security — segmentation, firewall rules, default passwords changed
Req 3:    Protect stored cardholder data — don't store CVV/PAN (use tokenization)
Req 4:    Encrypt cardholder data in transit (TLS 1.2+)
Req 5:    Malware protection — endpoint security, anti-malware
Req 6:    Develop secure systems — OWASP Top 10, code review, WAF
Req 7:    Access control — need-to-know access to cardholder data
Req 8:    Identify and authenticate users — MFA, unique IDs, password policy
Req 9:    Physical access controls (less relevant for cloud-native)
Req 10:   Log and monitor — audit trails for cardholder data access, 12-month retention
Req 11:   Test security — quarterly scans, annual pen test, file integrity monitoring
Req 12:   Security policy and incident response
```

### Scope Reduction (Most Important PCI Concept)
```
The best PCI strategy is to MINIMIZE SCOPE:
  
  Use a payment processor's hosted fields/checkout:
    Stripe Elements, Braintree Drop-in, Adyen Web Drop-in
    → Cardholder data never touches YOUR servers
    → Your SAQ scope may drop from SAQ D → SAQ A
    
  NEVER store:
    - Full card numbers (PAN) — use tokens from your processor
    - CVV/CVC after authorization — delete immediately
    - PIN blocks
    
  Tokenization: Replace PAN with a processor-issued token
    Your DB stores: tok_live_xxx (Stripe token) — not a card number
```

---

## 5. Zero Trust Architecture — Implementation for Small Teams

Zero Trust principle: **Never trust, always verify.** Every request authenticated, authorized, and logged regardless of network location.

### Three-Phase Implementation (12 Weeks)

**Phase 1 — Foundation (Weeks 1-2):**
```
□ INVENTORY: Document all users, services, APIs, and data stores
□ MFA: Enable everywhere, no exceptions
  - GitHub: Require org-wide MFA
  - AWS/GCP/Azure: MFA for console + API key rotation
  - All SaaS tools: SSO + MFA via IdP
□ SECRETS: Centralize with Doppler (free ≤3 users) or Infisical (open-source)
  - No secrets in .env committed to git
  - No secrets in environment variables baked into container images
□ AUDIT LOGGING: Enable on all systems
  - AWS: CloudTrail in all regions
  - Supabase: Database audit log enabled
  - Application: Auth, admin, and data access events
□ LEAST PRIVILEGE: Review and reduce IAM permissions
  - Use AWS IAM Access Analyzer to find unused permissions
  - Remove permissions not used in 90 days
```

**Phase 2 — Identity (Weeks 3-4):**
```
□ SSO: Implement for all developer tools (single IdP)
  - Okta, Auth0, or Google Workspace as identity provider
  - Connect: GitHub, AWS, Slack, Notion, Linear, etc.
□ OIDC FEDERATION FOR CI/CD: Eliminate static API keys
  - GitHub Actions → AWS: Use OIDC trust (no AWS_ACCESS_KEY_ID in secrets)
  - GitHub Actions → GCP: Workload Identity Federation
  Example for GitHub Actions → AWS:
    aws iam create-open-id-connect-provider \
      --url https://token.actions.githubusercontent.com \
      --client-id-list sts.amazonaws.com
□ WORKLOAD IDENTITY: Pods/services get credentials via platform identity
  - AWS: IRSA (IAM Roles for Service Accounts)
  - GCP: Workload Identity for GKE
  - No static access keys in code or Kubernetes secrets
```

**Phase 3 — Network & Continuous Verification (Weeks 5-8):**
```
□ MTLS BETWEEN SERVICES: Use cert-manager for auto-rotation (see cloud.md)
□ NETWORK SEGMENTATION: Default-deny network policies (see cloud.md)
□ SECRETS ROTATION: Automate rotation, detect hardcoded secrets in CI
□ CONTINUOUS ASSESSMENT: Weekly automated scans, monthly access reviews
□ JIT ACCESS: Just-in-time privileged access for production
  - AWS: Systems Manager Session Manager (no SSH ports open)
  - Break-glass procedure for emergency access
```

### Zero Trust Maturity Model (CISA Scale)

| Pillar | Traditional | Advanced | Optimal |
|--------|------------|----------|---------|
| **Identity** | Passwords + VPN | MFA + SSO | Continuous behavioral analysis + risk-based auth |
| **Devices** | Domain-joined | MDM enrolled | Real-time device health attestation |
| **Network** | Perimeter firewall | Micro-segmentation | Dynamic, workload-based policies |
| **Applications** | Perimeter access | Per-app auth | Continuous authorization with inline inspection |
| **Data** | Encryption at rest | Classification + DLP | Automated, policy-based protection |

---

## 6. GDPR & Privacy Engineering (Developer Checklist)

```
DATA MINIMIZATION:
  □ Collect only data you actually need
  □ Set retention periods — delete after purpose served
  □ Separate analytics from PII (pseudonymize)

CONSENT:
  □ Lawful basis documented for each data category
  □ Consent mechanism present where required (clear, unambiguous)
  □ Consent withdrawal mechanism as easy as giving consent

SUBJECT RIGHTS:
  □ Data subject access request (DSAR) process exists
  □ Right to deletion ("right to be forgotten") implemented
  □ Data portability for user-provided data

BREACH NOTIFICATION:
  □ 72-hour notification to supervisory authority
  □ Notification to affected individuals if high risk
  □ Internal process to detect and escalate potential breaches

TECHNICAL MEASURES:
  □ Encryption in transit and at rest
  □ Access logs for personal data
  □ Pseudonymization where possible
  □ DPAs with all data processors
```
