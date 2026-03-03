# Threat Intelligence Reference
## MITRE ATT&CK | 2024-2025 CVEs | Threat Actors | OSINT | Indicators of Compromise

> **Load this when:** Threat modeling, analyzing adversary behavior, CVE triage, threat hunting, mapping findings to ATT&CK, or evaluating threat actor TTPs.

---

## 1. 2024–2025 Threat Statistics (Primary Sources)

### Verizon DBIR 2024 — Key Data Points
- **10,626 confirmed breaches** analyzed across 94 countries (record high)
- **Exploitation of vulnerabilities** as initial access surged **180%** (driven by MOVEit zero-day)
- Ransomware + extortion: **32% of all breaches**
- Third-party involvement: **15% of breaches** (68% YoY increase)
- Median time to remediate 50% of CISA KEV critical vulns: **55 days**
- Human element present in **68% of breaches**
- Financially motivated attacks: **92%**

### CrowdStrike Global Threat Report 2025 — Key Data Points
- **79% of attacks** to gain initial access are **malware-free** (adversaries log in, not break in)
- Average eCrime **breakout time: 48 minutes** (fastest recorded: **51 seconds**)
- Voice phishing (vishing) surged **442% in H2 2024**
- China-nexus cyber operations increased **150%** across all sectors (up to **300%** in targeted industries)
- FAMOUS CHOLLIMA (DPRK): **304 incidents**, 40% involved insider threat operations
- Generative AI actively used in nation-state influence operations (election interference)

### IBM X-Force Threat Intelligence Index 2025 — Key Data Points
- **Valid credentials tied at #1** initial access: **30% of all intrusions**
- Infostealer emails surged **84% in 2024** (180% increase in early 2025 vs. 2023)
- More attackers **steal data (18%)** than **encrypt it (11%)** — shift from ransomware to pure extortion
- **70% of attacks** targeted critical infrastructure
- Manufacturing: **#1 most attacked industry** (4th consecutive year)
- **40,003 CVEs** published in 2024 — up 39%, record high

### IBM Cost of a Data Breach 2024 — Business Impact Data
| Metric | Value |
|--------|-------|
| Average breach cost | **$4.88 million** (10% YoY, largest jump since pandemic) |
| Mean time to identify (MTTI) | **194 days** |
| Mean time to contain (MTTC) | **64 days** |
| Total breach lifecycle | **258 days** |
| Healthcare (costliest industry) | **$9.77 million** (14th consecutive year) |
| US (costliest country) | **~$9.36 million** |
| AI/automation savings | **$1.88 million** less per breach |
| AI in prevention workflows | **$2.2 million savings** (45.6% reduction) |
| Credential-based breach lifecycle | **292 days** (longest of any initial access type) |

---

## 2. Most Exploited CVEs (2024)

Average time from disclosure to exploitation: **5 days**.
Edge devices and network infrastructure dominate the list.

| CVE | Product | CVSS | Exploited By | Notes |
|-----|---------|------|-------------|-------|
| CVE-2024-3400 | Palo Alto PAN-OS | **10.0** | Nation-state groups | Command injection, no auth required |
| CVE-2024-21887 | Ivanti Connect Secure | 9.1 | UNC5221 | Used to breach CISA itself |
| CVE-2024-55956 | Cleo MFT | 9.8 | Cl0p ransomware | Zero-day file transfer exploitation |
| CVE-2024-12356 | BeyondTrust | 9.8 | Silk Typhoon (China) | Linked to US Treasury breach |
| CVE-2024-1709 | ConnectWise ScreenConnect | **10.0** | Multiple ransomware groups | Auth bypass, mass exploitation |
| CVE-2024-6387 | OpenSSH (regreSSHion) | 8.1 | Widespread scanning | Race condition, 14M+ exposed servers |
| CVE-2024-23897 | Jenkins | 9.8 | APT groups | Arbitrary file read → RCE chain |

**Key insight:** All top exploited CVEs in 2024 are in edge/perimeter devices or network infrastructure — not internal application logic. Patch perimeter devices within 5 days of CVE disclosure.

---

## 3. MITRE ATT&CK — Essential Technique Mappings

### Initial Access (TA0001)
| Technique | ID | Frequency | Indicators |
|-----------|-----|----------|-----------|
| Valid Accounts | T1078 | #1 (30% IBM) | Logins from unusual geos/times, impossible travel |
| Phishing | T1566 | #1 (tied) | Attachment opens, link clicks from email client |
| Exploit Public-Facing App | T1190 | 180% surge (DBIR) | WAF alerts, scanner traffic, unexpected 200s |
| Supply Chain Compromise | T1195 | Growing | Unexpected package versions, hash mismatches |
| External Remote Services | T1133 | Common | VPN auth from unusual ASNs |

### Execution (TA0002)
| Technique | ID | Common In | Detection |
|-----------|-----|----------|-----------|
| Command & Scripting Interpreter | T1059 | All attack types | PowerShell/bash spawned from web process |
| User Execution | T1204 | Phishing | Office macro execution, script runner |
| Exploitation for Client Execution | T1203 | Drive-by | Browser/plugin crash logs |

### Privilege Escalation (TA0004)
| Technique | ID | Exploited Via |
|-----------|-----|-------------|
| Exploitation for Privilege Escalation | T1068 | Kernel vulns, IAM misconfigs |
| Abuse Elevation Control Mechanism | T1548 | sudo abuse, SUID bits |
| Valid Accounts | T1078 | Credential theft → higher-priv account |

### Defense Evasion (TA0005)
| Technique | ID | AI/Cloud Context |
|-----------|-----|----------------|
| Use Alternate Authentication Material | T1550 | JWT forgery, OAuth token theft |
| Impair Defenses | T1562 | Disable CloudTrail, delete logs |
| Hide Artifacts | T1564 | Files in /tmp, alternate data streams |

### Credential Access (TA0006)
| Technique | ID | 2025 Prevalence | Notes |
|-----------|-----|----------------|-------|
| OS Credential Dumping | T1003 | High | LSASS, /etc/shadow |
| Unsecured Credentials | T1552 | **Very High** | .env files, hardcoded in code, env vars |
| Steal Application Token | T1528 | High | JWT theft, OAuth token interception |
| Brute Force | T1110 | High | Infostealer-fueled credential stuffing |

### Exfiltration (TA0010)
| Technique | ID | 2025 Trend |
|-----------|-----|-----------|
| Exfiltration Over C2 Channel | T1041 | Standard |
| Transfer Data to Cloud Account | T1537 | Increasing (attacker-controlled S3/GDrive) |

---

## 4. Threat Actor Profiles (2025)

### Nation-State Groups Active in 2025

**Volt Typhoon (China / PRC)**
- Targets: US critical infrastructure (energy, water, transportation)
- TTPs: Living-off-the-land (LOLBins), SOHO router compromise, long-term persistence
- Key: Pre-positioning for potential conflict disruption, not espionage
- Detection: Unusual outbound traffic from network devices, LOLBin chains

**Silk Typhoon (China / APT27)**
- Targets: US government, defense, technology
- Notable: US Treasury breach via BeyondTrust CVE (Dec 2024)
- TTPs: N-day exploitation, supply chain, living-off-the-land

**Sandworm (Russia / GRU Unit 74455)**
- Targets: Ukraine, European energy/infrastructure
- TTPs: Destructive wiper malware, OT/ICS targeting, supply chain (NotPetya origin)

**FAMOUS CHOLLIMA / Lazarus Group (DPRK)**
- Scale: 304 incidents tracked (CrowdStrike 2025)
- 40% of incidents involved insider threat operations
- TTPs: Fake job interviews, fraudulent IT workers planted in companies
- Financial motivation: Crypto theft to fund weapons programs

### eCrime Groups

**Cl0p**
- Specialty: MFT (Managed File Transfer) zero-days — MOVEit, GoAnywhere, Cleo
- Model: Mass exploitation → extortion without traditional ransomware deployment
- TTPs: T1190, T1537, data-theft only exfiltration

**Black Basta**
- Fast-movers: 48-minute average breakout after initial access
- Entry: VPN credential theft, phishing, voice phishing
- TTPs: Qakbot remnants, vishing social engineering

---

## 5. Indicators of Compromise (IOC) Triage Framework

### IOC Quality Pyramid (Pyramid of Pain)
```
Hash values         → Trivial for attacker to change (lowest pain)
IP addresses        → Easy to change
Domain names        → Somewhat painful to change  
Network artifacts   → Harder to change
Host artifacts      → Harder to change
Tools               → Significant pain to change
TTPs                → Very hard to change (highest value, highest pain)
```

**Rule:** Hunt for TTPs, not just hashes. Hash-based detection fails when attacker recompiles.

### IOC Sources (2025)
```bash
# CISA Known Exploited Vulnerabilities (authoritative)
curl https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json

# MITRE ATT&CK STIX data
curl https://raw.githubusercontent.com/mitre/cti/master/enterprise-attack/enterprise-attack.json

# AlienVault OTX (community threat intel)
# VirusTotal (hash/domain/IP lookup)
# Shodan (exposed services: shodan.io)
# Censys (attack surface monitoring)
```

---

## 6. Threat Modeling Frameworks

### STRIDE (per component)
| Threat | Mitigation | Common In Vibe Apps |
|--------|-----------|---------------------|
| **S**poofing | Authentication | JWT alg:none, missing auth |
| **T**ampering | Integrity controls | No CSRF, no input validation |
| **R**epudiation | Audit logging | No security event logs |
| **I**nformation Disclosure | Least privilege | NEXT_PUBLIC_ secrets, RLS off |
| **D**enial of Service | Rate limiting | No rate limits on auth endpoints |
| **E**levation of Privilege | Authorization | Auth without authz (78% of AI code) |

### Trust Boundary Analysis (where to focus)
```
HIGH RISK trust boundaries:
  User → Application server (all input is untrusted)
  Application → Database (parameterize everything)
  Application → External API (validate all responses)
  Application → File system (path traversal, arbitrary write)
  LLM → Tool execution (prompt injection → tool misuse)
  Container → Host (escape, privilege escalation)
  
DOCUMENT for every data flow:
  1. What data crosses this boundary?
  2. Who controls data on each side?
  3. What validation happens at the boundary?
  4. What's the blast radius if this boundary is breached?
```

---

## 7. OSINT Reconnaissance Patterns

### Attack Surface Discovery
```bash
# Subdomain enumeration
subfinder -d example.com -silent | httpx -silent

# Technology fingerprinting
whatweb https://example.com
wappalyzer https://example.com  # (browser extension)

# Shodan search for exposed services
shodan search "org:CompanyName" --fields ip_str,port,hostnames

# Certificate transparency (find all subdomains via certs)
curl "https://crt.sh/?q=%.example.com&output=json" | jq '.[].name_value' | sort -u

# GitHub dorking (find exposed secrets)
# In GitHub search: org:company-name "api_key" OR "secret" OR "password"

# Wayback Machine (find old endpoints)
waybackurls example.com | grep -E '\.(php|asp|aspx|env|config|bak)'
```

### Exposed Secret Patterns (GitDorking)
```
"NEXT_PUBLIC_" site:github.com
"sk_live_" site:github.com
"AKIA" site:github.com  # AWS Access Key ID prefix
"eyJhbGciOiJIUzI1NiJ9" site:github.com  # JWT with HS256
"service_role" supabase site:github.com
filename:.env "password" site:github.com
```
