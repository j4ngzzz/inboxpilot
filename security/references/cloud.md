# Cloud Security Reference
## AWS | GCP | Azure | Supabase | Firebase | Vercel | Kubernetes | IaC

> **Load this when:** Reviewing cloud infrastructure, IaC (Terraform/CDK), Kubernetes manifests, container images, serverless configs, or any of the major cloud platforms.

---

## 1. AWS — Critical Misconfigurations from Real Pentests

### IMDSv1 SSRF — The Capital One Pattern
IMDSv1 enabled the **2019 Capital One breach**: 100M+ records, $150M+ in costs.
IMDSv1 allows unauthenticated HTTP GET to `169.254.169.254` — any SSRF can steal IAM credentials.

```bash
# ❌ IMDSv1 attack chain — steal IAM credentials via SSRF
curl http://169.254.169.254/latest/meta-data/iam/security-credentials/
curl http://169.254.169.254/latest/meta-data/iam/security-credentials/ROLE-NAME
# Returns: AccessKeyId, SecretAccessKey, Token → full AWS access

# ✅ IMDSv2 blocks this (requires PUT + custom header — most SSRF exploits can't do both)
TOKEN=$(curl -X PUT "http://169.254.169.254/latest/api/token" \
  -H "X-aws-ec2-metadata-token-ttl-seconds: 21600")
curl -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/

# Enforce IMDSv2 on ALL instances
aws ec2 modify-instance-metadata-options \
  --instance-id i-XXXXX \
  --http-tokens required \
  --http-put-response-hop-limit 1

# Enforce organization-wide via SCP
aws organizations create-policy --type SERVICE_CONTROL_POLICY \
  --content '{"Version":"2012-10-17","Statement":[{"Effect":"Deny","Action":"ec2:RunInstances","Resource":"*","Condition":{"StringNotEquals":{"ec2:MetadataHttpTokens":"required"}}}]}'
```

### IAM Privilege Escalation
**Most common path: `iam:PassRole` + `lambda:CreateFunction`**
1. Attacker creates Lambda function, passes high-privilege role to it
2. Invokes Lambda to assume that role → full escalation
3. CloudTrail does NOT log `iam:PassRole` as a standalone event

**Rhino Security Labs documents 21+ IAM escalation methods.** Key mitigations:

```bash
# Audit for dangerous permission combinations
aws iam list-policies --scope Local --query 'Policies[*].PolicyName'

# Check for overpermissive policies
aws iam get-policy-version --policy-arn arn:... --version-id v1

# IAM Access Analyzer — find unintended public/cross-account access
aws accessanalyzer create-analyzer --analyzer-name prod-analyzer --type ACCOUNT

# Detect unused permissions (generate least-privilege policies)
aws iam generate-service-last-accessed-details --arn arn:aws:iam::123:role/MyRole
```

### S3 Bucket Audit
```bash
# Audit ALL buckets for public access
for bucket in $(aws s3api list-buckets --query 'Buckets[].Name' --output text); do
  echo "=== $bucket ==="
  aws s3api get-public-access-block --bucket $bucket 2>/dev/null || echo "NO PUBLIC ACCESS BLOCK SET"
  aws s3api get-bucket-policy-status --bucket $bucket 2>/dev/null
done

# Enforce block public access org-wide
aws s3control put-public-access-block \
  --account-id 123456789012 \
  --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

### AWS Security Baseline Checklist
```
□ IMDSv2 enforced on all EC2 instances (require hop limit = 1)
□ MFA required for all IAM users (especially root)
□ Root account: no access keys, MFA enabled, not used for daily operations
□ CloudTrail enabled in all regions with S3 + CloudWatch Logs destination
□ Config Rules enabled (s3-bucket-public-read-prohibited, etc.)
□ GuardDuty enabled in all regions
□ Security Hub enabled with AWS Foundational Security Best Practices
□ VPC Flow Logs enabled for all VPCs
□ S3 Block Public Access enabled at account level
□ Secrets in Secrets Manager or Parameter Store (not env vars or code)
□ KMS customer-managed keys for sensitive data at rest
□ No long-term IAM access keys (use IRSA/instance profiles/OIDC federation)
```

---

## 2. Supabase — The Vibe-Coder Database (Critical Defaults)

### RLS Configuration
**RLS is DISABLED by default on SQL-created tables.**
- Tables created via Dashboard: RLS enabled ✅
- Tables created via raw SQL: RLS disabled ❌ (the default)
- **83% of exposed Supabase databases involve RLS misconfigurations**
- CVE-2025-48757 affected 170+ Lovable-generated applications
- One Lovable app exposed 18,000+ users' data including partial payment info

```sql
-- ALWAYS enable RLS on every table
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

-- User-owns-data pattern (SELECT wrapper for performance)
CREATE POLICY "Users own their data"
ON posts FOR ALL TO authenticated
USING ((SELECT auth.uid()) = author_id);
-- CRITICAL: Use TO authenticated, NOT TO public (excludes anon key)
-- CRITICAL: Wrap auth.uid() in SELECT for performance (evaluated once per query, not per row)

-- Views bypass RLS by default — fix with security_invoker (Postgres 15+)
CREATE VIEW public_profiles WITH (security_invoker = true)
  AS SELECT id, username, bio FROM profiles;

-- Audit: Find tables WITHOUT RLS enabled
SELECT schemaname, tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public' AND rowsecurity = false;
```

### Key Management
```
anon key      → Public, safe to embed in client-side code IF RLS is correct
service_role  → GOD MODE — bypasses ALL RLS — NEVER expose client-side
                Store in: server-side env vars only
                Never prefix with: NEXT_PUBLIC_
                
Test exposure: If service_role is in .env.local AND referenced in client component = CRITICAL vuln
```

### Supabase Security Checklist
```
□ RLS enabled on ALL public schema tables
□ service_role key NEVER in client-side code or NEXT_PUBLIC_ vars
□ Policies use TO authenticated (not TO public)  
□ auth.uid() wrapped in SELECT in policies
□ Views use security_invoker = true
□ Edge Functions use server-side Supabase client (with service_role), never client-side
□ Database webhook secrets stored as Vault secrets, not env vars
□ Postgres extensions: disable unused ones (especially pg_net in sensitive deployments)
```

---

## 3. Firebase Security

### The 125 Million Record Exposure
In March 2024, researchers found **900+ websites** with misconfigured Firebase rules exposing **125 million+ records** including plaintext passwords.

**Test your Firebase database:**
```bash
# If this returns data, you're exposed to the internet
curl https://YOUR-PROJECT-ID.firebaseio.com/.json

# Test specific paths
curl https://YOUR-PROJECT-ID.firebaseio.com/users.json
curl https://YOUR-PROJECT-ID.firebaseio.com/admin.json
```

**Minimum Firebase security rules:**
```javascript
// Firestore rules
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    // DENY ALL by default — explicitly allow only what's needed
    match /{document=**} {
      allow read, write: if false;
    }
    
    // Users can only read/write their own data
    match /users/{userId} {
      allow read, write: if request.auth != null && request.auth.uid == userId;
    }
    
    // Public read, authenticated write
    match /posts/{postId} {
      allow read: if true;
      allow write: if request.auth != null;
    }
  }
}
```

### Firebase API Key Warning (Truffle Security 2025)
```
⚠️ Firebase API keys are NORMALLY safe to embed client-side.
⚠️ EXCEPTION: When the Generative Language API (Gemini) is enabled on the SAME GCP project,
   those API keys silently gain access to Gemini endpoints.
⚠️ Truffle Security found ~3,000 public API keys authenticating to Gemini.
⚠️ FIX: Use separate GCP projects for Firebase and Gemini. 
         OR: Restrict API key to specific APIs in GCP Console.
```

---

## 4. Vercel / Netlify Environment Variables

```
NEXT_PUBLIC_* prefix = INLINED INTO JAVASCRIPT BUNDLE AT BUILD TIME
                       = Visible in browser DevTools → Sources → any .js file
                       = Anyone can extract it

Vercel blocked 17,000+ deployments in 30 days for exposed secrets.
1,000+ developers nearly leaked Supabase backend keys via NEXT_PUBLIC_.

Safe pattern:
  NEXT_PUBLIC_API_URL=https://api.example.com    ✅ Non-secret config OK
  API_SECRET_KEY=sk-...                           ✅ Server-only (no prefix)
  NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_live_...  ✅ Publishable key is designed for client
  
  NEXT_PUBLIC_DATABASE_URL=postgres://...          ❌ CRITICAL — database credentials exposed
  NEXT_PUBLIC_OPENAI_API_KEY=sk-...               ❌ CRITICAL — API key exposed
  NEXT_PUBLIC_STRIPE_SECRET_KEY=sk_live_...       ❌ CRITICAL — financial credentials exposed
  NEXT_PUBLIC_SUPABASE_SERVICE_ROLE=eyJ...        ❌ CRITICAL — bypasses all RLS
```

---

## 5. Kubernetes Security

### Pod Security & RBAC
```yaml
# Pod Security Context — enforce non-root, read-only filesystem
apiVersion: v1
kind: Pod
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000
    fsGroup: 2000
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: [ALL]
    resources:
      limits:
        memory: "256Mi"
        cpu: "500m"
      requests:
        memory: "128Mi"
        cpu: "100m"
```

```yaml
# RBAC — least privilege service account
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: app-role
  namespace: production
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list"]
  resourceNames: ["app-config"]  # Name-specific access
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: app-role-binding
subjects:
- kind: ServiceAccount
  name: app-sa
roleRef:
  kind: Role
  name: app-role
  apiGroup: rbac.authorization.k8s.io
```

### Network Policies (Default Deny)
```yaml
# Default deny all traffic — then explicitly allow
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-app-to-db
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes: [Egress]
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    ports:
    - port: 5432
```

### mTLS Without a Service Mesh (cert-manager)
```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: service-a-mtls
spec:
  secretName: service-a-mtls-certs
  duration: 720h        # 30 days
  renewBefore: 168h     # Auto-renew 7 days before expiry
  privateKey:
    algorithm: ECDSA
    size: 256
  usages: [server auth, client auth]
  dnsNames:
    - service-a.production.svc.cluster.local
  issuerRef:
    name: mtls-ca-issuer
    kind: ClusterIssuer
```

---

## 6. Container Security

```bash
# Scan container images (Trivy — all-in-one)
trivy image --severity CRITICAL --exit-code 1 myapp:latest

# All-in-one: vulns + secrets + misconfigs
trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL .

# IaC scan (Terraform, Kubernetes, Dockerfile)
trivy config --severity HIGH,CRITICAL ./terraform/

# Dockerfile best practices
# ✅ Use minimal base images
FROM cgr.dev/chainguard/node:latest  # Distroless, no shell, minimal attack surface
# ✅ Run as non-root
USER 1000:1000
# ✅ Use COPY not ADD (ADD can fetch from URLs)
COPY package*.json ./
# ✅ Pin base image to digest
FROM node:20.11.0-alpine@sha256:abc123...
```

**Dockerfile security checklist:**
```
□ Non-root USER specified
□ Base image pinned to digest (not just tag)
□ No secrets in ENV or ARG (visible in image layers)
□ .dockerignore excludes .env, .git, node_modules, credentials
□ COPY preferred over ADD
□ Multi-stage build to minimize attack surface
□ No curl|bash patterns in RUN commands
□ READ-ONLY filesystem where possible
```

---

## 7. IaC Security (Terraform)

```bash
# Scan Terraform before apply
trivy config --severity HIGH,CRITICAL ./terraform/
checkov -d ./terraform --framework terraform
tfsec .

# Detect drift between IaC and live infrastructure
driftctl scan

# Conftest — policy as code (OPA)
conftest test terraform/plan.json
```

**Critical Terraform patterns:**
```hcl
# ❌ Dangerous: public S3 bucket
resource "aws_s3_bucket_public_access_block" "example" {
  block_public_acls       = false  # WRONG
  block_public_policy     = false  # WRONG
}

# ✅ Correct: full public access block
resource "aws_s3_bucket_public_access_block" "example" {
  bucket                  = aws_s3_bucket.example.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ✅ Encryption at rest
resource "aws_s3_bucket_server_side_encryption_configuration" "example" {
  bucket = aws_s3_bucket.example.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.s3_key.arn
    }
  }
}
```

---

## 8. Workload Identity & Secrets Management

### Vault Dynamic Credentials (Gold Standard)
```bash
# Vault generates unique, short-lived credentials per service instance
vault write database/roles/app-readonly \
  db_name="prod-postgres" \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' 
    VALID UNTIL '{{expiration}}'; 
    GRANT SELECT ON ALL TABLES IN SCHEMA public TO \"{{name}}\";" \
  default_ttl="1h" max_ttl="24h"

# App requests fresh credentials — each instance gets unique creds
vault read database/creds/app-readonly
# Returns: username: v-token-app-read-xyz123, password: A1a-random..., lease: 1h
```

### AWS IRSA — Pods Get AWS Credentials Without Static Keys
```bash
eksctl create iamserviceaccount \
  --name my-app-sa \
  --namespace production \
  --cluster my-cluster \
  --attach-policy-arn arn:aws:iam::123456789:policy/MyAppPolicy \
  --approve
```

### Secrets Management Tools (Small Team)
| Tool | Free Tier | Best For |
|------|-----------|---------|
| Doppler | ≤3 users free | Vibe-coder, startup |
| Infisical | Open-source (MIT) | Self-hosted option |
| AWS Secrets Manager | Pay per secret | AWS-native |
| HashiCorp Vault | Open-source | Enterprise, multi-cloud |
