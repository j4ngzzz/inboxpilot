"use client";

import { useState } from "react";
import { ReportUploader } from "./ReportUploader";
import { SummaryStats } from "./SummaryStats";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { EmptyState } from "@/components/ui/EmptyState";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { FileText } from "@phosphor-icons/react";
import { useDmarcSummary } from "@/hooks/useDmarcSummary";
import { DMARC_DAYS_OPTIONS } from "@/lib/constants";
import type { DmarcSourceSummary } from "@/lib/types";

interface DmarcReportsTabProps {
  domainId: string | null;
}

const SOURCE_COLUMNS: Column<DmarcSourceSummary>[] = [
  { key: "source_ip", header: "Source IP", render: (v) => <span className="font-mono text-xs">{String(v)}</span> },
  { key: "org_name", header: "Organization", render: (v) => String(v ?? "—") },
  { key: "count", header: "Total", align: "right", sortable: true },
  { key: "pass_count", header: "Pass", align: "right", sortable: true, render: (v) => <span style={{ color: "var(--color-success)" }}>{String(v)}</span> },
  { key: "fail_count", header: "Fail", align: "right", sortable: true, render: (v) => <span style={{ color: Number(v) > 0 ? "var(--color-error)" : "var(--color-text-muted)" }}>{String(v)}</span> },
];

export function DmarcReportsTab({ domainId }: DmarcReportsTabProps) {
  const [days, setDays] = useState(30);
  const { data, isLoading } = useDmarcSummary(domainId, days);

  if (!domainId) {
    return (
      <EmptyState
        icon={<FileText size={36} />}
        title="Domain not registered"
        description="Run a health check first to register this domain."
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Upload section */}
      <div
        className="rounded-card p-4"
        style={{ background: "var(--color-surface)", border: "var(--card-border)" }}
      >
        <h3
          className="text-sm font-semibold mb-3"
          style={{ color: "var(--color-text-primary)" }}
        >
          Upload DMARC Report
        </h3>
        <ReportUploader domainId={domainId} />
      </div>

      {/* Time period selector */}
      <div className="flex items-center gap-3">
        <p className="text-xs uppercase font-medium" style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}>
          Period
        </p>
        <div className="flex gap-1">
          {DMARC_DAYS_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              onClick={() => setDays(opt.value)}
              className="px-3 py-1 rounded text-xs font-medium transition-colors"
              style={{
                background: days === opt.value ? "var(--color-brand)" : "var(--color-bg-subtle)",
                color: days === opt.value ? "var(--primitive-neutral-0)" : "var(--color-text-secondary)",
                border: "1px solid var(--color-border)",
              }}
            >
              {opt.label.replace("Last ", "")}
            </button>
          ))}
        </div>
      </div>

      {/* Stats */}
      {isLoading ? (
        <div className="grid grid-cols-4 gap-3">
          {[1, 2, 3, 4].map((i) => <SkeletonCard key={i} lines={2} showHeader={false} />)}
        </div>
      ) : data && data.total_reports > 0 ? (
        <>
          <SummaryStats summary={data} />

          {data.sources.length > 0 && (
            <div
              className="rounded-card overflow-hidden"
              style={{ border: "var(--card-border)", background: "var(--color-surface)" }}
            >
              <div className="px-4 py-3" style={{ borderBottom: "1px solid var(--color-border-subtle)" }}>
                <h3 className="text-sm font-semibold" style={{ color: "var(--color-text-primary)" }}>
                  Sending Sources
                </h3>
              </div>
              <DataTable
                columns={SOURCE_COLUMNS}
                rows={data.sources}
                keyField="source_ip"
                emptyText="No sources found"
              />
            </div>
          )}
        </>
      ) : (
        <EmptyState
          icon={<FileText size={36} />}
          title="No DMARC reports yet"
          description="Upload a DMARC aggregate report above to see pass/fail analysis."
        />
      )}
    </div>
  );
}
