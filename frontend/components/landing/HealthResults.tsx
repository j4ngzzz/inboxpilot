"use client";

import type { UseQueryResult } from "@tanstack/react-query";
import type { DnsCheckResponse } from "@/lib/types";
import { ScoreGauge } from "@/components/ui/ScoreGauge";
import { AuthBadge } from "@/components/ui/AuthBadge";
import { PolicyBadge } from "@/components/ui/PolicyBadge";
import { DnsRecordCard } from "@/components/ui/DnsRecordCard";
import { SkeletonCard, SkeletonLine } from "@/components/ui/Skeleton";
import { ErrorAlert } from "@/components/ui/ErrorAlert";
import { motion } from "framer-motion";

interface HealthResultsProps {
  domain: string;
  query: UseQueryResult<DnsCheckResponse>;
  onRunDiagnostic: () => void;
}

export function HealthResults({ domain, query, onRunDiagnostic }: HealthResultsProps) {
  if (query.isLoading) {
    return (
      <div className="space-y-3 mt-4" aria-live="polite" aria-busy="true">
        <SkeletonCard lines={3} />
        <SkeletonLine width="80%" />
        <SkeletonLine width="60%" />
      </div>
    );
  }

  if (query.isError) {
    return (
      <div className="mt-4">
        <ErrorAlert message={`Could not check ${domain}. The domain may not exist or DNS lookup failed.`} />
      </div>
    );
  }

  if (!query.data) return null;

  const { spf, dkim, dmarc, mx } = query.data;

  // Simple score: 33 per passing component
  const score =
    (spf.valid ? 34 : 0) +
    (dkim[0]?.valid ? 33 : 0) +
    (dmarc.valid ? 33 : 0);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
      className="space-y-4 mt-4"
      aria-live="polite"
    >
      {/* Score + badges row */}
      <div
        className="rounded-card p-4 flex items-center gap-6 flex-wrap"
        style={{
          background: "var(--color-surface)",
          border: "var(--card-border)",
        }}
      >
        <ScoreGauge score={score} size="md" label="DNS Score" />
        <div className="flex flex-col gap-2">
          <div className="flex gap-3 flex-wrap">
            <AuthBadge label="SPF" valid={spf.valid} />
            <AuthBadge label="DKIM" valid={dkim[0]?.valid ?? null} />
            <AuthBadge label="DMARC" valid={dmarc.valid} />
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs" style={{ color: "var(--color-text-muted)" }}>
              Policy:
            </span>
            <PolicyBadge policy={dmarc.policy} />
          </div>
          {mx.length > 0 && (
            <p className="text-xs" style={{ color: "var(--color-text-muted)" }}>
              {mx.length} MX record{mx.length !== 1 ? "s" : ""} — primary:{" "}
              <span className="font-mono">{mx[0].hostname}</span>
            </p>
          )}
        </div>
      </div>

      {/* Expandable DNS record details */}
      <div className="space-y-2">
        <DnsRecordCard
          title="SPF Record"
          status={spf.valid ? "pass" : spf.record ? "fail" : "warn"}
          summary={spf.record ?? "No record found"}
        >
          {spf.record ? (
            <div className="space-y-2">
              <code
                className="block text-xs p-2 rounded overflow-x-auto"
                style={{
                  background: "var(--color-bg-subtle)",
                  color: "var(--color-text-secondary)",
                  fontFamily: "var(--font-geist-mono)",
                }}
              >
                {spf.record}
              </code>
              {spf.warnings.length > 0 && (
                <ul className="space-y-1">
                  {spf.warnings.map((w, i) => (
                    <li key={i} className="text-xs" style={{ color: "var(--color-warning)" }}>
                      {w}
                    </li>
                  ))}
                </ul>
              )}
              {spf.errors.length > 0 && (
                <ul className="space-y-1">
                  {spf.errors.map((e, i) => (
                    <li key={i} className="text-xs" style={{ color: "var(--color-error)" }}>
                      {e}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ) : (
            <p className="text-xs" style={{ color: "var(--color-error)" }}>
              No SPF record found. Add a TXT record to authenticate your sending servers.
            </p>
          )}
        </DnsRecordCard>

        <DnsRecordCard
          title="DKIM"
          status={dkim[0]?.valid ? "pass" : dkim.length > 0 ? "fail" : "warn"}
          summary={
            dkim.length > 0
              ? `${dkim.length} selector${dkim.length !== 1 ? "s" : ""} checked`
              : "No selectors checked"
          }
        >
          {dkim.length > 0 ? (
            <div className="space-y-3">
              {dkim.map((d) => (
                <div key={d.selector} className="space-y-1">
                  <div className="flex items-center gap-2">
                    <AuthBadge label={d.selector} valid={d.valid} />
                    {d.key_type && (
                      <span
                        className="text-xs font-mono"
                        style={{ color: "var(--color-text-muted)" }}
                      >
                        {d.key_type} {d.key_bits ? `${d.key_bits}b` : ""}
                      </span>
                    )}
                  </div>
                  {d.errors.length > 0 && (
                    <ul className="space-y-0.5">
                      {d.errors.map((e, i) => (
                        <li key={i} className="text-xs" style={{ color: "var(--color-error)" }}>
                          {e}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs" style={{ color: "var(--color-text-muted)" }}>
              No DKIM selectors configured or detected.
            </p>
          )}
        </DnsRecordCard>

        <DnsRecordCard
          title="DMARC Record"
          status={dmarc.valid ? "pass" : dmarc.record ? "fail" : "warn"}
          summary={dmarc.record ?? "No record found"}
        >
          {dmarc.record ? (
            <div className="space-y-2">
              <code
                className="block text-xs p-2 rounded overflow-x-auto"
                style={{
                  background: "var(--color-bg-subtle)",
                  color: "var(--color-text-secondary)",
                  fontFamily: "var(--font-geist-mono)",
                }}
              >
                {dmarc.record}
              </code>
              <div className="flex items-center gap-4 text-xs">
                <span style={{ color: "var(--color-text-muted)" }}>
                  Policy: <PolicyBadge policy={dmarc.policy} />
                </span>
                {dmarc.pct !== null && (
                  <span style={{ color: "var(--color-text-muted)" }}>
                    pct: <span className="font-mono">{dmarc.pct}%</span>
                  </span>
                )}
              </div>
              {dmarc.rua.length > 0 && (
                <p className="text-xs" style={{ color: "var(--color-text-muted)" }}>
                  Reports to: {dmarc.rua.join(", ")}
                </p>
              )}
            </div>
          ) : (
            <p className="text-xs" style={{ color: "var(--color-error)" }}>
              No DMARC record found. Add a TXT record at _dmarc.{domain}.
            </p>
          )}
        </DnsRecordCard>

        <DnsRecordCard
          title="MX Records"
          status={mx.length > 0 ? "pass" : "warn"}
          summary={`${mx.length} mail server${mx.length !== 1 ? "s" : ""}`}
        >
          {mx.length > 0 ? (
            <div className="space-y-1">
              {mx.map((m) => (
                <div
                  key={`${m.hostname}-${m.priority}`}
                  className="flex items-center justify-between text-xs"
                >
                  <span className="font-mono" style={{ color: "var(--color-text-secondary)" }}>
                    {m.hostname}
                  </span>
                  <div className="flex items-center gap-3">
                    <span style={{ color: "var(--color-text-muted)" }}>
                      priority {m.priority}
                    </span>
                    <AuthBadge label="STARTTLS" valid={m.starttls} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs" style={{ color: "var(--color-error)" }}>
              No MX records found for this domain.
            </p>
          )}
        </DnsRecordCard>
      </div>

      {/* CTA */}
      <button
        onClick={onRunDiagnostic}
        className="btn-interactive w-full py-3 rounded text-sm font-semibold"
        style={{
          background: "var(--btn-primary-bg)",
          color: "var(--btn-primary-text)",
          boxShadow: "var(--btn-shadow)",
        }}
      >
        Run Full Diagnostic for {domain}
      </button>
    </motion.div>
  );
}
