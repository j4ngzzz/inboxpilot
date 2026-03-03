# Defensive Patterns Reference
## SIGMA Rules | Splunk SPL | Microsoft Sentinel KQL | Hardening Configs | Architecture Patterns

> **Load this when:** Writing detection rules, querying SIEM data, hardening systems, building monitoring, or designing defensive architecture.

---

## 1. SIGMA Rules — Platform-Agnostic Detection

SIGMA rules convert to any SIEM via `sigma-cli`. Write once, deploy everywhere.

### SQL Injection Detection
```yaml
title: SQL Injection Attempt in Web Logs
id: a9b3c8e1-4f2d-4a5b-8c6e-7d3f9a1b2c4e
status: experimental
description: Detects SQL injection patterns in web server access logs
author: security-team
date: 2025/01/01
logsource:
  category: webserver
detection:
  selection:
    cs-uri-query|contains:
      - "' OR '1'='1"
      - "' OR 1=1"
      - "UNION SELECT"
      - "'; DROP TABLE"
      - "'; DROP DATABASE"
      - "exec xp_cmdshell"
      - "WAITFOR DELAY"
      - "SLEEP("
      - "BENCHMARK("
      - "--"
      - "1=1--"
  condition: selection
level: high
tags:
  - attack.initial_access
  - attack.t1190
  - owasp.a03
falsepositives:
  - Legitimate database administration queries in development environments
```

### Brute Force with Threshold
```yaml
title: Web Application Brute Force Login Attempts
id: b2c4d6e8-1a3b-5c7d-9e1f-2a4b6c8d0e2f
status: stable
logsource:
  category: webserver
detection:
  selection:
    cs-uri-stem|contains:
      - "/login"
      - "/auth"
      - "/signin"
      - "/api/login"
      - "/api/auth"
      - "/wp-login.php"
    sc-status:
      - 401
      - 403
  condition: selection | count() by c-ip > 20
  timeframe: 5m
level: medium
tags:
  - attack.credential_access
  - attack.t1110
```

### Log4Shell / JNDI Injection
```yaml
title: Log4Shell JNDI Exploitation Attempt
id: c3d5e7f9-2b4c-6d8e-0f2a-3b5c7d9e1f3a
status: stable
description: Detects Log4j JNDI injection attempts in any log field
logsource:
  category: webserver
detection:
  keywords:
    - '${jndi:ldap:/'
    - '${jndi:rmi:/'
    - '${jndi:dns:/'
    - '%24%7Bjndi:'
    - '${jndi:${lower:'
    - '${${::-j}${::-n}${::-d}${::-i}:'
  condition: keywords
level: critical
tags:
  - attack.initial_access
  - attack.t1190
  - cve.2021.44228
```

### Credential Stuffing (Successful Login After Multiple Failures)
```yaml
title: Credential Stuffing — Successful Login After Failures
id: d4e6f8a0-3c5d-7e9f-1a3b-4c6d8e0f2a4b
status: experimental
logsource:
  category: webserver
detection:
  failures:
    cs-uri-stem|contains: ["/login", "/auth", "/signin"]
    sc-status: [401, 403]
  success:
    cs-uri-stem|contains: ["/login", "/auth", "/signin"]
    sc-status: 200
  timeframe: 30m
  condition: (failures | count() by c-ip > 10) and success
level: high
tags:
  - attack.credential_access
  - attack.t1110.004
```

### Web Shell Detection
```yaml
title: Potential Web Shell Access
id: e5f7a9b1-4d6e-8f0a-2b4c-5d7e9f1a3b5c
status: experimental
logsource:
  category: webserver
detection:
  shell_paths:
    cs-uri-stem|contains:
      - "cmd.php"
      - "shell.php"
      - "c99.php"
      - "r57.php"
      - "webshell"
      - ".asp?cmd="
      - ".jsp?cmd="
  shell_params:
    cs-uri-query|contains:
      - "cmd="
      - "command="
      - "exec="
      - "shell="
      - "whoami"
      - "id;"
      - "uname+"
      - "net+user"
  condition: shell_paths or shell_params
level: critical
tags:
  - attack.persistence
  - attack.t1505.003
```

### Convert SIGMA to SIEM Formats
```bash
# Install sigma-cli
pip install sigma-cli

# Convert to Splunk SPL
sigma convert -t splunk rule.yml > rule.spl

# Convert to Elasticsearch
sigma convert -t elasticsearch rule.yml > rule.json

# Convert to Microsoft Sentinel KQL
sigma convert -t microsoft365defender rule.yml > rule.kql

# Convert all rules in directory
sigma convert -t splunk rules/ > all-rules.spl
```

---

## 2. Splunk SPL — Copy-Paste Ready

### SQL Injection Detection
```spl
index=web sourcetype=access_combined OR sourcetype=iis
| eval url_lower=lower(uri)
| where match(url_lower, "('|--|;|union\s+select|exec\s+xp_|drop\s+table|waitfor\s+delay|1=1|sleep\(|benchmark\()")
| stats count as attempts, values(uri) as uris, values(useragent) as agents by clientip, status
| where attempts > 3
| sort - attempts
| eval risk_score=case(attempts>50,"CRITICAL", attempts>20,"HIGH", attempts>5,"MEDIUM", true(),"LOW")
```

### Brute Force with Successful Follow-up (Compromise Indicator)
```spl
index=web sourcetype=access_combined
| eval login_result=if(status==200, "success", if(status==401 OR status==403, "failure", "other"))
| stats 
    count(eval(login_result="failure")) as failures, 
    count(eval(login_result="success")) as successes,
    earliest(_time) as first_attempt,
    latest(_time) as last_attempt
    by clientip
| where failures > 50 AND successes > 0
| eval compromise_indicator=if(successes>0 AND failures>50, "LIKELY_COMPROMISED", "MONITORING")
| sort - failures
```

### Web Shell Detection
```spl
index=web sourcetype=access_combined
| where 
    match(uri, "(cmd\.(php|asp|jsp)|shell\.php|c99\.php|webshell|r57\.php)")
    OR match(uri_query, "(cmd=|command=|exec=).*(whoami|id|uname|net\+user|passwd|shadow)")
| stats count, values(uri) as shell_uris, values(uri_query) as params by clientip, host
| sort - count
```

### AWS CloudTrail — Suspicious API Calls
```spl
index=aws sourcetype=aws:cloudtrail
| eval risk=case(
    eventName IN ("CreateUser","AttachUserPolicy","AttachRolePolicy","PutUserPolicy","CreateAccessKey"), "HIGH",
    eventName IN ("ConsoleLogin","GetCredentialReport","ListUsers"), "MEDIUM",
    true(), "LOW")
| where risk="HIGH"
| stats count by userIdentity.arn, eventName, sourceIPAddress, awsRegion
| where count > 0
| sort - count
```

### Failed Login Spike (Infostealer Credential Use)
```spl
index=auth sourcetype=sshd OR sourcetype=sudo
| bucket span=5m _time
| stats count as login_attempts by _time, src_ip, user
| eventstats avg(login_attempts) as avg_attempts, stdev(login_attempts) as stdev_attempts
| where login_attempts > (avg_attempts + (3 * stdev_attempts))
| table _time, src_ip, user, login_attempts, avg_attempts
```

### Data Exfiltration (Large Outbound Transfers)
```spl
index=network sourcetype=palo_alto OR sourcetype=cisco_asa
| where bytes_out > 104857600  (-- 100MB threshold)
| eval dest_type=case(
    cidrmatch("10.0.0.0/8", dest_ip), "internal",
    cidrmatch("172.16.0.0/12", dest_ip), "internal",
    cidrmatch("192.168.0.0/16", dest_ip), "internal",
    true(), "external")
| where dest_type="external"
| stats sum(bytes_out) as total_bytes, values(dest_ip) as destinations by src_ip
| eval total_mb=round(total_bytes/1048576,2)
| sort - total_mb
| where total_mb > 500
```

---

## 3. Microsoft Sentinel KQL — Copy-Paste Ready

### Brute Force with Subsequent Success (Credential Compromise)
```kql
let FailedLogins = SigninLogs
| where TimeGenerated > ago(24h)
| where ResultType == "50126"  // Invalid username or password
| summarize FailCount = count(), Countries = make_set(LocationDetails.countryOrRegion) 
  by IPAddress, UserPrincipalName;
let SuccessfulLogins = SigninLogs
| where TimeGenerated > ago(24h)
| where ResultType == "0"
| summarize SuccessCount = count(), SuccessTime = min(TimeGenerated) 
  by IPAddress, UserPrincipalName;
FailedLogins
| join kind=inner SuccessfulLogins on IPAddress, UserPrincipalName
| where FailCount > 10
| extend RiskLevel = case(FailCount > 100, "CRITICAL", FailCount > 30, "HIGH", "MEDIUM")
| project IPAddress, UserPrincipalName, FailCount, SuccessCount, SuccessTime, Countries, RiskLevel
| sort by FailCount desc
```

### Suspicious OAuth Consent Grant (Illicit Consent Attack)
```kql
AuditLogs
| where OperationName == "Consent to application"
| extend Permissions = tostring(TargetResources[0].modifiedProperties)
| where Permissions has_any (
    "ReadWrite.All", 
    "Mail.Read", 
    "Files.ReadWrite", 
    "Directory.ReadWrite",
    "Mail.ReadWrite",
    "Calendars.ReadWrite"
)
| extend InitiatedByUser = tostring(InitiatedBy.user.userPrincipalName)
| extend AppName = tostring(TargetResources[0].displayName)
| project TimeGenerated, InitiatedByUser, AppName, Permissions
| order by TimeGenerated desc
```

### Web Shell Process Execution (Defender for Endpoint)
```kql
DeviceProcessEvents
| where TimeGenerated > ago(24h)
| where InitiatingProcessFileName in~ ("w3wp.exe", "httpd.exe", "nginx.exe", "java.exe", "php.exe", "python.exe")
| where FileName in~ ("cmd.exe", "powershell.exe", "bash", "sh", "whoami.exe", "net.exe", "certutil.exe")
| project TimeGenerated, DeviceName, InitiatingProcessFileName, FileName, ProcessCommandLine, AccountName
| order by TimeGenerated desc
```

### Impossible Travel (Geographic Anomaly)
```kql
SigninLogs
| where TimeGenerated > ago(1h)
| where ResultType == "0"  // Successful logins only
| summarize Locations = make_list(pack("time", TimeGenerated, "country", LocationDetails.countryOrRegion, "ip", IPAddress)) 
  by UserPrincipalName
| mv-expand Locations
| extend EventTime = todatetime(Locations.time), Country = tostring(Locations.country)
| sort by UserPrincipalName, EventTime asc
| serialize
| extend PrevCountry = prev(Country), PrevTime = prev(EventTime), PrevUser = prev(UserPrincipalName)
| where UserPrincipalName == PrevUser
| where Country != PrevCountry
| extend TimeDiff = datetime_diff('minute', EventTime, PrevTime)
| where TimeDiff < 120  // Two different countries within 2 hours = impossible
| project UserPrincipalName, FromCountry=PrevCountry, ToCountry=Country, TimeDiffMinutes=TimeDiff
```

### AWS CloudTrail via Sentinel (Security Events)
```kql
AWSCloudTrail
| where TimeGenerated > ago(24h)
| where EventTypeName in ("AwsApiCall", "AwsConsoleSignIn")
| where ErrorCode != "NoSuchEntityException"
| where EventName in (
    "CreateUser", "AttachUserPolicy", "PutUserPolicy", 
    "CreateAccessKey", "UpdateAccessKey",
    "DeleteTrail", "StopLogging", "UpdateTrail",  // Defense evasion
    "GetSecretValue", "ListSecrets"               // Credential access
)
| extend RiskLevel = case(
    EventName in ("DeleteTrail", "StopLogging"), "CRITICAL",
    EventName in ("CreateUser", "AttachUserPolicy"), "HIGH",
    "MEDIUM"
)
| project TimeGenerated, UserIdentityArn, EventName, SourceIpAddress, AwsRegion, RiskLevel
| sort by TimeGenerated desc
```

---

## 4. Hardening Configurations

### Linux Server Hardening
```bash
# ==========================================
# SSH HARDENING
# ==========================================
cat >> /etc/ssh/sshd_config << 'EOF'
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
AuthorizedKeysFile .ssh/authorized_keys
X11Forwarding no
AllowTcpForwarding no
ClientAliveInterval 300
ClientAliveCountMax 2
MaxAuthTries 3
LoginGraceTime 60
Protocol 2
EOF
systemctl restart sshd

# ==========================================
# KERNEL HARDENING (sysctl)
# ==========================================
cat >> /etc/sysctl.d/99-security.conf << 'EOF'
# IP Spoofing protection
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.default.rp_filter = 1

# Disable ICMP redirects
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0

# Disable source routing
net.ipv4.conf.all.accept_source_route = 0
net.ipv6.conf.all.accept_source_route = 0

# Enable SYN flood protection
net.ipv4.tcp_syncookies = 1

# Disable IPv6 if not used
net.ipv6.conf.all.disable_ipv6 = 1

# Restrict core dumps
fs.suid_dumpable = 0

# ASLR
kernel.randomize_va_space = 2
EOF
sysctl -p /etc/sysctl.d/99-security.conf

# ==========================================
# AUTOMATIC SECURITY UPDATES
# ==========================================
apt install unattended-upgrades -y
cat > /etc/apt/apt.conf.d/50unattended-upgrades << 'EOF'
Unattended-Upgrade::Allowed-Origins {
    "${distro_id}:${distro_codename}-security";
};
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "02:00";
EOF
```

### nginx Security Hardening
```nginx
# /etc/nginx/conf.d/security.conf

# Security headers
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload" always;
add_header X-Frame-Options "DENY" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
add_header X-XSS-Protection "1; mode=block" always;

# Hide nginx version
server_tokens off;

# Limit request methods
if ($request_method !~ ^(GET|HEAD|POST|PUT|DELETE|OPTIONS)$) {
    return 405;
}

# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=auth:10m rate=5r/m;

server {
    # Auth endpoint rate limiting
    location ~ ^/(login|auth|register|forgot-password) {
        limit_req zone=auth burst=10 nodelay;
        proxy_pass http://backend;
    }
    
    # API rate limiting
    location /api/ {
        limit_req zone=api burst=50 nodelay;
        proxy_pass http://backend;
    }
    
    # Block common scanning paths
    location ~* (\.git|\.env|\.htaccess|wp-admin|xmlrpc\.php) {
        return 404;
    }
}
```

### Node.js / Express Security Middleware
```javascript
import express from 'express';
import helmet from 'helmet';
import rateLimit from 'express-rate-limit';
import mongoSanitize from 'express-mongo-sanitize';
import xss from 'xss-clean';
import hpp from 'hpp';

const app = express();

// Security headers (comprehensive)
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'"],
      styleSrc: ["'self'", "'unsafe-inline'"],
      imgSrc: ["'self'", 'blob:', 'data:'],
      objectSrc: ["'none'"],
      upgradeInsecureRequests: [],
    },
  },
  hsts: { maxAge: 63072000, includeSubDomains: true, preload: true },
  noSniff: true,
  frameguard: { action: 'deny' },
  referrerPolicy: { policy: 'strict-origin-when-cross-origin' },
}));

// Global rate limiting
app.use(rateLimit({
  windowMs: 15 * 60 * 1000,  // 15 minutes
  max: 100,
  standardHeaders: true,
  legacyHeaders: false,
}));

// Auth endpoint rate limiting (stricter)
app.use('/api/auth', rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 10,
  message: 'Too many authentication attempts, please try again later.',
}));

// Sanitize user input
app.use(mongoSanitize());  // Against NoSQL injection
app.use(xss());            // Against XSS

// Prevent HTTP parameter pollution
app.use(hpp({ whitelist: ['sort', 'filter'] }));

// Body size limits
app.use(express.json({ limit: '10kb' }));
app.use(express.urlencoded({ extended: true, limit: '10kb' }));
```

---

## 5. Defensive Architecture Patterns

### Defense in Depth Layers
```
LAYER 1 — PERIMETER:
  WAF (OWASP CRS, rate limiting, geo-blocking)
  DDoS protection (Cloudflare, AWS Shield)
  
LAYER 2 — NETWORK:
  VPC with private subnets (no public IPs on app servers)
  Security groups (minimal inbound, deny-all default)
  Network ACLs as second layer
  
LAYER 3 — APPLICATION:
  Authentication (every endpoint)
  Authorization (ownership + role)
  Input validation (schema enforcement, parameterized queries)
  Output encoding (CSP, XSS prevention)
  
LAYER 4 — DATA:
  Encryption at rest (KMS)
  Encryption in transit (TLS 1.2+)
  Row-level security (RLS in Postgres/Supabase)
  Data classification + access controls
  
LAYER 5 — IDENTITY:
  MFA everywhere
  Short-lived credentials (IRSA, workload identity)
  Privileged access management
  Session management (short expiry + rotation)
  
LAYER 6 — MONITORING:
  Comprehensive logging (auth, admin, data access)
  SIEM with detection rules
  Alerting on anomalies
  Regular access reviews
```

### Secure API Design Checklist
```
AUTHENTICATION:
  □ Every endpoint requires auth (no exceptions without explicit design decision)
  □ Token format: httpOnly cookie + CSRF token OR Authorization header
  □ Token expiry: 15 min access token, 7 day refresh
  □ Algorithm pinned (RS256 or Ed25519 preferred)

AUTHORIZATION:
  □ Every resource access checks ownership (not just authentication)
  □ Role-based access for function-level operations
  □ Admin endpoints on separate path/subdomain + additional auth factor

INPUT:
  □ Schema validation on ALL inputs (Zod, Joi, or equivalent)
  □ Request size limits enforced
  □ File upload: type validation, size limits, virus scan, renamed on server

OUTPUT:
  □ Minimal data returned (no internal IDs, no debug info, no stack traces)
  □ Error messages generic (don't leak implementation details)
  □ Sensitive fields stripped before response (passwords, internal metadata)

TRANSPORT:
  □ HTTPS only (redirect HTTP → HTTPS)
  □ HSTS preloaded
  □ All security headers present (see above)

OPERATIONS:
  □ Rate limiting on all endpoints, stricter on auth
  □ Request logging with correlation IDs
  □ Health endpoints don't expose internal state
  □ API versioning (allows deprecation without breaking changes)
```
