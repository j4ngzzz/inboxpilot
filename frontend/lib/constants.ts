import type { DiagnosticStepName, ScoreColor } from "./types";

// ─────────────────────────────────────────────────────────────────
// STEP LABELS (WebSocket progress steps)
// ─────────────────────────────────────────────────────────────────

export const STEP_LABELS: Record<DiagnosticStepName, string> = {
  started:        "Initializing",
  dns_check:      "DNS & Authentication",
  blacklist_check:"Blacklist Scan",
  inbox_test:     "Inbox Placement",
  spam_check:     "Spam Score",
  llm_analysis:   "AI Analysis",
  health_score:   "Computing Score",
};

export const STEP_ORDER: DiagnosticStepName[] = [
  "started",
  "dns_check",
  "blacklist_check",
  "inbox_test",
  "spam_check",
  "llm_analysis",
  "health_score",
];

// ─────────────────────────────────────────────────────────────────
// SCORE THRESHOLDS
// ─────────────────────────────────────────────────────────────────

export function getScoreColor(score: number | null): ScoreColor {
  if (score === null) return "unknown";
  if (score >= 80) return "success";
  if (score >= 50) return "warning";
  return "error";
}

// ─────────────────────────────────────────────────────────────────
// DMARC REPORT OPTIONS
// ─────────────────────────────────────────────────────────────────

export const DMARC_DAYS_OPTIONS = [
  { value: 7,   label: "Last 7 days" },
  { value: 30,  label: "Last 30 days" },
  { value: 90,  label: "Last 90 days" },
  { value: 365, label: "Last 365 days" },
] as const;

// ─────────────────────────────────────────────────────────────────
// API PATH CONSTANTS
// ─────────────────────────────────────────────────────────────────

export const API_PATHS = {
  domains:            "/api/domains",
  domainHealth:       (domain: string) => `/api/domains/${domain}/health`,
  domainHistory:      (domain: string) => `/api/domains/${domain}/health/history`,
  diagnosticTrigger:  (domain: string) => `/api/diagnostics/${domain}`,
  diagnosticLatest:   (domain: string) => `/api/diagnostics/${domain}/latest`,
  dmarcUpload:        "/api/dmarc-reports/upload",
  dmarcSummary:       (domainId: string) => `/api/dmarc-reports/${domainId}/summary`,
} as const;

// ─────────────────────────────────────────────────────────────────
// DOMAIN VALIDATION
// ─────────────────────────────────────────────────────────────────

export const DOMAIN_REGEX =
  /^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$/;
