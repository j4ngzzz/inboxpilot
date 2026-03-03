# Incident Response Reference
## PICERL Framework | Playbooks | Forensic Commands | Containment | Communication

> **Load this when:** An active incident is suspected or confirmed, anomalous behavior is detected, IOCs are found, a breach is reported, or containment decisions need to be made.

> ⚡ **EMERGENCY PROTOCOL:** If an active breach is in progress → Jump directly to **Phase 2: Containment** → preserve evidence → THEN analyze.

---

## 0. Immediate Response Decision Tree

```
IS THIS AN ACTIVE INCIDENT?
│
├─ YES — System being actively exploited RIGHT NOW
│   └─► CONTAIN FIRST. Isolate affected systems from network.
│        Preserve memory snapshot. THEN investigate.
│
├─ SUSPECTED — Anomaly detected, unclear if breach
│   └─► START INVESTIGATION. Do NOT isolate yet (lose attacker visibility).
│        Enable enhanced logging. Establish timeline.
│
└─ HISTORICAL — Evidence of past breach, attacker may be gone
    └─► SCOPE FIRST. How far did they get? What did they take?
         Preserve all evidence. Determine notification obligations.

CONTAINMENT SPEED vs. EVIDENCE PRESERVATION:
  Active/spreading threat  → Contain immediately (accept evidence loss)
  Limited/contained threat → Preserve evidence while containing
  Confirmed data exfil     → Legal counsel BEFORE containment decision
```

---

## 1. PICERL Framework

### Phase 1: PREPARATION (Before Incidents)
```
□ Asset inventory complete (you can't protect what you don't know you have)
□ Security contact list current (CISO, Legal, PR, Exec, Law Enforcement)
□ IR retainer established (security firm on contract, not first contact during breach)
□ Runbooks written for top 5 incident types specific to your stack
□ Out-of-band communication channel available (if primary systems compromised)
□ Backup verified and restoration tested (not just created)
□ Log retention: 90 days minimum, 1 year for compliance
□ Tabletop exercise conducted in last 12 months
□ Legal/breach notification requirements documented by jurisdiction
```

### Phase 2: IDENTIFICATION
```
IDENTIFY indicators across all sources:
  ├─ SIEM alerts → Check defensive-patterns.md for detection rules
  ├─ Endpoint alerts (EDR)
  ├─ Network anomalies (flow logs, DNS queries, unusual outbound)
  ├─ User reports ("my account was doing weird things")
  ├─ Third-party notification (law enforcement, researcher, dark web monitoring)
  └─ Routine log review

ESTABLISH:
  □ What is the scope? (one system, one user, one region, or widespread?)
  □ What is the initial access vector? (credential, exploit, supply chain?)
  □ What is the timeline? (when did it start, what's the earliest indicator?)
  □ Is the attacker still present? (active vs. historical breach)
  □ What data/systems are at risk? (classify by sensitivity)
  □ What are our notification obligations? (GDPR 72hr, HIPAA 60 days, SEC 4 days)
```

### Phase 3: CONTAINMENT

**Short-term containment (immediate, 0-2 hours):**
```bash
# Isolate compromised host (keep powered on for forensics)
# Option A: Network isolation via firewall/security group
aws ec2 modify-instance-attribute --instance-id i-XXXX \
  --groups sg-ISOLATED  # Security group with no inbound/outbound

# Option B: Block at network level
# Quarantine VLAN, null route IP, shut port on switch

# Disable compromised credentials immediately
aws iam update-access-key --access-key-id AKIAXXXX --status Inactive
# Revoke OAuth tokens, invalidate JWTs (rotate secret)
# Disable compromised user accounts (NOT delete — preserve audit trail)

# Block known attacker IPs at perimeter (WAF/Security Group)
# Document: timestamp, who made change, what was changed
```

**Memory acquisition (before any shutdown):**
```bash
# Linux — acquire volatile data BEFORE any changes
date && uptime && who && ps auxf > /ir/process_list_$(date +%Y%m%d_%H%M%S).txt
netstat -anp > /ir/network_connections_$(date +%Y%m%d_%H%M%S).txt
ss -anp >> /ir/network_connections_$(date +%Y%m%d_%H%M%S).txt
ls -la /proc/*/exe 2>/dev/null > /ir/proc_exe_$(date +%Y%m%d_%H%M%S).txt

# Full memory dump (LiME kernel module)
sudo insmod lime.ko "path=/ir/memory_$(date +%Y%m%d_%H%M%S).lime format=lime"
```

**Long-term containment (hours to days):**
```
□ Password reset for all potentially compromised accounts (NOT just confirmed)
□ Revoke and rotate ALL credentials in affected systems
□ Deploy enhanced monitoring on adjacent systems
□ Segment affected network segment from rest of environment
□ Enable additional logging on all systems in blast radius
□ Consider deception technology (honeypots) to monitor attacker
```

### Phase 4: ERADICATION
```
□ Identify and remove ALL attacker artifacts (backdoors, webshells, cron jobs, startup items)
□ Patch the initial access vulnerability
□ Verify no persistence mechanisms remain
□ Clean or rebuild affected systems from known-good images
□ Rotate ALL credentials that could have been exposed (not just confirmed)
□ Scan all adjacent systems for same indicators
□ Verify integrity of critical system files (file hashes vs. baseline)
```

### Phase 5: RECOVERY
```
□ Restore from known-good backups (verify integrity before restoration)
□ Rebuild compromised systems from scratch (don't trust cleaned systems for critical infrastructure)
□ Verify business functionality before returning to production
□ Enable enhanced monitoring during return to operations
□ Staged recovery (restore least-sensitive systems first)
□ Watch for re-compromise indicators after restoration
□ Document all changes made during incident
```

### Phase 6: LESSONS LEARNED
```
(Complete within 2 weeks of incident resolution)

□ Root cause analysis: How did the attacker get in?
□ Detection gap analysis: Why didn't we detect this sooner?
□ Containment effectiveness: What slowed response?
□ Documentation: Full incident timeline documented
□ Action items: Specific controls to prevent recurrence (with owners and deadlines)
□ Update IR runbooks based on lessons
□ Share indicators with ISAC/CISA if applicable
□ Update threat model based on new information
```

---

## 2. Incident Playbooks

### Playbook: Credential Compromise / Account Takeover
```
INDICATORS: 
  - Login from unusual geography/ASN
  - Impossible travel (login from NYC, then Tokyo 30 min later)
  - Password reset not initiated by user
  - MFA prompts user didn't trigger
  - API calls from unfamiliar source

IMMEDIATE ACTIONS:
  1. Disable the compromised account (NOT delete)
  2. Revoke all active sessions/tokens for the account
  3. Enable enhanced logging for the account
  4. Identify: What did the account access in the last 24-72 hours?
  5. Check for: New API keys created, new users invited, settings changed
  6. Notify user via out-of-band channel (not email if email is compromised)
  
SCOPE DETERMINATION:
  - Was MFA bypassed? → Investigate SIM swap, OAuth, session hijack
  - Was it credential stuffing? → Check if credentials appear in breach databases
  - Was it phishing? → Check for similar attacks against other accounts
  
RECOVERY:
  - Issue new credentials via verified channel
  - Require MFA re-enrollment
  - Review and reverse unauthorized changes
  - Monitor account for 30 days post-recovery
```

### Playbook: Web Shell / RCE Discovery
```
INDICATORS:
  - Unusual process spawned from web server (w3wp.exe → cmd.exe, httpd → bash)
  - New .php/.asp files in web root with obfuscated content
  - Outbound connections from web server to unusual IPs
  - File access patterns inconsistent with application behavior

IMMEDIATE ACTIONS:
  1. DO NOT restart web server (destroys volatile evidence)
  2. Snapshot the filesystem and memory immediately
  3. Identify the web shell file(s)
  4. Check web logs for first access and subsequent activity
  5. Identify ALL commands executed via the web shell
  6. Determine: Was the shell dropped via upload, RCE, or path traversal?

FORENSIC COMMANDS:
  # Find recently modified files (potential web shells)
  find /var/www -name "*.php" -newer /var/www/index.php -exec ls -la {} \;
  find /var/www -name "*.php" | xargs grep -l "eval\|base64_decode\|system\|passthru" 2>/dev/null

  # Check for suspicious processes spawned from web server
  ps auxf | grep -A5 -B5 "httpd\|nginx\|apache"
  
  # Network connections from web server
  netstat -anp | grep -E "httpd|nginx|apache|php"

SCOPE: Did attacker pivot internally? Check lateral movement indicators.
```

### Playbook: Ransomware / Extortion
```
FIRST 15 MINUTES:
  1. DO NOT PAY — escalate to legal/exec immediately
  2. Isolate ALL affected systems from network (cut network, not power)
  3. Preserve memory on systems not yet encrypted (attacker may still be present)
  4. Identify: How many systems are affected? Is encryption still spreading?
  5. Identify: What data was exfiltrated before encryption? (check DNS, outbound logs)

COMMUNICATION (legal counsel first):
  - Identify breach notification obligations immediately
  - US: CISA (888-282-0870), FBI IC3 (ic3.gov)
  - Preserve all communications (potential evidence)
  - Do NOT publicly disclose until legal review

RECOVERY DECISION TREE:
  Backups exist + tested → Restore (fastest, no ransom)
  Backups exist + untested → Attempt restore, have decryptor as backup
  No backups → Evaluate decryptor availability at nomoreransom.org FIRST

DO NOT:
  - Reboot encrypted systems (may destroy decryption keys in memory)
  - Delete ransom notes or indicators (needed for decryption and investigation)
  - Pay without law enforcement notification
```

### Playbook: Data Exfiltration / Breach Notification
```
INDICATORS:
  - Large outbound transfers to unusual IPs/cloud services
  - Database queries exporting full tables
  - Mass download of sensitive files
  - Data found on dark web or paste sites

SCOPE ASSESSMENT:
  □ What data was exposed? (PII, financial, health, credentials)
  □ How many individuals affected?
  □ What was the exposure window? (first access to detection)
  □ Is data still being exfiltrated?

NOTIFICATION OBLIGATIONS:
  GDPR:  72 hours to supervisory authority; "undue delay" to individuals if high risk
  HIPAA: 60 days to HHS, media if >500 in state, individuals
  PCI:   Immediate to card brands and acquiring bank
  SEC:   4 business days (material incidents for public companies)
  CCPA:  Expedient notice to consumers (no defined window)
  State laws: 49 states have separate breach notification laws — check by affected individuals' states
```

---

## 3. Forensic Investigation Commands

### Linux Forensics
```bash
# === SYSTEM STATE ===
uname -a; date; uptime; who; w > /ir/system_state.txt

# === PROCESS INVESTIGATION ===
ps auxf                                          # Process tree
ls -la /proc/*/exe 2>/dev/null | grep deleted   # Deleted executables still running
cat /proc/$(pgrep suspicious_proc)/cmdline       # Full command line

# === NETWORK INVESTIGATION ===
netstat -anp && ss -anp                         # All connections + listening
lsof -i -n -P                                   # Open network files
iptables -L -n -v                               # Firewall rules

# === FILE SYSTEM INVESTIGATION ===
find / -newer /tmp -type f 2>/dev/null | head -50   # Recently modified files
find / -perm -4000 -type f 2>/dev/null              # SUID files
ls -la /tmp /var/tmp /dev/shm                        # Common staging areas
find / -name "*.php" -exec grep -l "eval\|system\|base64_decode" {} \;

# === PERSISTENCE MECHANISMS ===
crontab -l && cat /etc/crontab && ls /etc/cron.*     # Cron jobs
systemctl list-units --type=service --state=enabled  # Enabled services
ls -la ~/.bashrc ~/.bash_profile /etc/profile.d/     # Shell startup files
find / -name "authorized_keys" 2>/dev/null           # SSH backdoors

# === LOG ANALYSIS ===
last -F && lastb -F                              # Login history + failures
grep "Failed password\|Accepted password" /var/log/auth.log | tail -100
grep "sudo" /var/log/auth.log | grep -v "session closed"
journalctl -n 1000 --since "2 hours ago"
```

### AWS/Cloud Forensics
```bash
# CloudTrail: Find events for a specific IP in the last 7 days
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=SourceIPAddress,AttributeValue=1.2.3.4 \
  --start-time $(date -d '7 days ago' +%s) \
  --query 'Events[*].{Time:EventTime,User:Username,Event:EventName,Source:SourceIPAddress}'

# Find all actions by a specific access key
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=AKIAXXXXXXXXXX

# Check for newly created IAM users/keys (last 24 hours)
aws iam list-users --query 'Users[?CreateDate>=`2025-01-01`]'
aws iam list-access-keys --query 'AccessKeyMetadata[?CreateDate>=`2025-01-01`]'

# GuardDuty findings
aws guardduty list-findings --detector-id DETECTOR_ID \
  --finding-criteria '{"Criterion":{"severity":{"Gte":7}}}'
```

---

## 4. Communication Templates

### Internal Escalation (First 30 Minutes)
```
TO: [Security Lead / CISO / CTO]
TIME: [Timestamp]
INCIDENT ID: [INC-YYYY-MMDD-XXX]

SEVERITY: [P1 Critical / P2 High / P3 Medium]
STATUS: [Investigating / Contained / Eradicating]

SUMMARY: [1-2 sentences: what happened, what systems affected]

CONFIRMED FACTS:
  - Initial detection: [time]
  - Affected systems: [list]
  - Initial access vector: [if known]
  - Data potentially at risk: [types]
  - Is attacker still active: [yes/no/unknown]

IMMEDIATE ACTIONS TAKEN:
  - [Action 1, time, by whom]
  - [Action 2, time, by whom]

NEXT ACTIONS (next 2 hours):
  - [Action with owner and ETA]

DECISIONS NEEDED FROM YOU:
  - [Specific decisions requiring leadership input]
  
NEXT UPDATE: [Time]
```

### Breach Notification (Legal Review Required Before Sending)
```
[Use legal-reviewed template. Key elements:]
  - What happened (plain language, not technical jargon)
  - What information was involved (specific data types)
  - What we are doing (specific actions, not vague "taking security seriously")
  - What you can do (specific steps for affected individuals)
  - Where to get more information (dedicated phone/email, not primary support)
  - When this occurred and when we discovered it
  - Contact information for questions
```
