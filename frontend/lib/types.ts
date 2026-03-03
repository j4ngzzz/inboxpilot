// ─────────────────────────────────────────────────────────────────
// API RESPONSE ENVELOPE
// ─────────────────────────────────────────────────────────────────

export interface APIResponse<T> {
  data: T | null;
  error: string | null;
}

export interface APIMeta {
  task_id?: string;
  websocket_url?: string;
  [key: string]: unknown;
}

export interface APIResponseWithMeta<T> {
  data: T | null;
  error: string | null;
  meta?: APIMeta;
}

// ─────────────────────────────────────────────────────────────────
// DOMAIN
// ─────────────────────────────────────────────────────────────────

export interface DomainCreateRequest {
  domain: string;
  user_id: string;
}

export interface DomainResponse {
  id: string;       // UUID
  domain: string;
  user_id: string;
  created_at: string;
}

// ─────────────────────────────────────────────────────────────────
// DNS HEALTH CHECK
// ─────────────────────────────────────────────────────────────────

export interface SpfResult {
  record: string | null;
  valid: boolean;
  mechanisms: string[];
  includes: string[];
  all_mechanism: string | null;
  warnings: string[];
  errors: string[];
  raw: string | null;
}

export interface DkimResult {
  selector: string;
  record: string | null;
  valid: boolean;
  key_type: string | null;
  key_bits: number | null;
  errors: string[];
}

export interface DmarcResult {
  record: string | null;
  valid: boolean;
  policy: "reject" | "quarantine" | "none" | null;
  subdomain_policy: string | null;
  pct: number | null;
  rua: string[];
  ruf: string[];
  sp: string | null;
  adkim: string | null;
  aspf: string | null;
  errors: string[];
}

export interface MxHost {
  hostname: string;
  priority: number;
  starttls: boolean | null;
  rdns: string | null;
  dnssec: boolean | null;
}

export interface DnsCheckResponse {
  domain: string;
  spf: SpfResult;
  dkim: DkimResult[];
  dmarc: DmarcResult;
  mx: MxHost[];
  checked_at: string;
}

export interface DnsCheckHistoryItem {
  id: string;
  domain: string;
  checked_at: string;
  spf_valid: boolean;
  dkim_valid: boolean;
  dmarc_valid: boolean;
  dmarc_policy: "reject" | "quarantine" | "none" | null;
  has_starttls: boolean | null;
  has_rdns: boolean | null;
  has_dnssec: boolean | null;
}

// ─────────────────────────────────────────────────────────────────
// DIAGNOSTICS
// ─────────────────────────────────────────────────────────────────

export interface DiagnosticRequest {
  domain: string;
  user_id: string;
  include_inbox_test?: boolean;
  include_spam_check?: boolean;
  from_address?: string;
  subject?: string;
  html_body?: string;
  text_body?: string;
}

export interface DiagnosticTriggerResponse {
  task_id: string;
  domain: string;
  status: string;
  websocket_url: string;
}

export interface HealthScoreDetail {
  score: number | null;
  label: string;
  status: "pass" | "fail" | "warn" | "unknown";
  details: string | null;
}

export interface HealthScoreFactors {
  spf: HealthScoreDetail;
  dkim: HealthScoreDetail;
  dmarc: HealthScoreDetail;
  blacklist: HealthScoreDetail;
  inbox_placement: HealthScoreDetail;
  spam_score: HealthScoreDetail;
}

export interface DiagnosticSummaryResponse {
  id: string;
  domain: string;
  task_id: string;
  status: "pending" | "running" | "complete" | "failed";
  overall_score: number | null;
  score_factors: HealthScoreFactors | null;
  findings_count: number;
  total_blacklist_listings: number;
  llm_score: number | null;
  llm_summary: string | null;
  llm_recommendations: string[] | null;
  created_at: string;
  completed_at: string | null;
}

// ─────────────────────────────────────────────────────────────────
// DMARC REPORTS
// ─────────────────────────────────────────────────────────────────

export interface DmarcUploadResponse {
  report_id: string;
  domain_id: string;
  org_name: string;
  date_range_begin: string;
  date_range_end: string;
  total_messages: number;
  pass_count: number;
  fail_count: number;
}

export interface DmarcSummaryResponse {
  domain_id: string;
  days: number;
  total_reports: number;
  total_messages: number;
  pass_count: number;
  fail_count: number;
  pass_rate: number;
  sources: DmarcSourceSummary[];
}

export interface DmarcSourceSummary {
  source_ip: string;
  org_name: string | null;
  count: number;
  pass_count: number;
  fail_count: number;
}

// ─────────────────────────────────────────────────────────────────
// WEBSOCKET PROTOCOL
// ─────────────────────────────────────────────────────────────────

export type DiagnosticStepName =
  | "started"
  | "dns_check"
  | "blacklist_check"
  | "inbox_test"
  | "spam_check"
  | "llm_analysis"
  | "health_score";

export type DiagnosticStepStatus =
  | "pending"
  | "running"
  | "complete"
  | "failed"
  | "skipped";

export interface DiagnosticProgress {
  type: "progress";
  task_id: string;
  step: DiagnosticStepName;
  status: DiagnosticStepStatus;
  progress: number;       // 0-100
  detail: string;
  timestamp: string;
}

export interface DiagnosticComplete {
  type: "complete";
  task_id: string;
  domain: string;
  overall_score: number;
  score_factors: HealthScoreFactors;
  timestamp: string;
}

export interface DiagnosticError {
  type: "error";
  task_id: string;
  message: string;
  timestamp: string;
}

export type DiagnosticWSMessage =
  | DiagnosticProgress
  | DiagnosticComplete
  | DiagnosticError;

// ─────────────────────────────────────────────────────────────────
// CLIENT-SIDE TYPES
// ─────────────────────────────────────────────────────────────────

export interface DomainEntry {
  domain: string;
  domainId: string;    // UUID from backend
  addedAt: string;     // ISO timestamp
  lastScore: number | null;
}

export interface Finding {
  type: "error" | "warning" | "info";
  title: string;
  description: string;
  recommendation: string | null;
}

export type ScoreColor = "success" | "warning" | "error" | "unknown";
