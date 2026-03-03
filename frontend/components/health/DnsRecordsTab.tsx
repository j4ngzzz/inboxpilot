"use client";

import { useQueryClient } from "@tanstack/react-query";
import { ArrowClockwise } from "@phosphor-icons/react";
import { SpfDetails } from "./SpfDetails";
import { DkimDetails } from "./DkimDetails";
import { DmarcDetails } from "./DmarcDetails";
import { MxTransportDetails } from "./MxTransportDetails";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { AuthBadge } from "@/components/ui/AuthBadge";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { ErrorAlert } from "@/components/ui/ErrorAlert";
import { useHealthCheck } from "@/hooks/useHealthCheck";
import { useHealthHistory } from "@/hooks/useHealthHistory";
import type { DnsCheckHistoryItem } from "@/lib/types";

interface DnsRecordsTabProps {
  domain: string;
}

const HISTORY_COLUMNS: Column<DnsCheckHistoryItem>[] = [
  {
    key: "checked_at",
    header: "Date",
    render: (v) =>
      new Date(String(v)).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      }),
    sortable: true,
  },
  {
    key: "spf_valid",
    header: "SPF",
    render: (v) => <AuthBadge label={v ? "pass" : "fail"} valid={Boolean(v)} />,
  },
  {
    key: "dkim_valid",
    header: "DKIM",
    render: (v) => <AuthBadge label={v ? "pass" : "fail"} valid={Boolean(v)} />,
  },
  {
    key: "dmarc_valid",
    header: "DMARC",
    render: (v) => <AuthBadge label={v ? "pass" : "fail"} valid={Boolean(v)} />,
  },
  {
    key: "dmarc_policy",
    header: "Policy",
    render: (v) => (
      <span className="font-mono text-xs" style={{ color: "var(--color-text-secondary)" }}>
        {String(v ?? "—")}
      </span>
    ),
  },
  {
    key: "has_starttls",
    header: "STARTTLS",
    render: (v) =>
      v === null ? (
        <span style={{ color: "var(--color-text-muted)" }}>—</span>
      ) : (
        <AuthBadge label={v ? "yes" : "no"} valid={Boolean(v)} />
      ),
  },
];

export function DnsRecordsTab({ domain }: DnsRecordsTabProps) {
  const queryClient = useQueryClient();
  const { data, isLoading, error, refetch, isFetching } = useHealthCheck(domain);
  const { data: history } = useHealthHistory(domain);

  const handleRefresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["health", domain] });
    void refetch();
  };

  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3, 4].map((i) => <SkeletonCard key={i} lines={2} />)}
      </div>
    );
  }

  if (error || !data) {
    return (
      <ErrorAlert
        message="Failed to load DNS records. The domain may not exist or DNS lookup timed out."
        dismissible={false}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <button
          onClick={handleRefresh}
          disabled={isFetching}
          className="btn-interactive flex items-center gap-2 px-3 py-1.5 rounded text-xs font-medium"
          style={{
            background: "var(--color-bg-subtle)",
            color: "var(--color-text-secondary)",
            border: "var(--card-border)",
            opacity: isFetching ? 0.6 : 1,
          }}
          aria-label="Refresh DNS records"
        >
          <ArrowClockwise
            size={14}
            className={isFetching ? "animate-spin-fast" : ""}
            aria-hidden="true"
          />
          Refresh
        </button>
      </div>

      <div className="space-y-2">
        <SpfDetails spf={data.spf} />
        <DkimDetails dkim={data.dkim} />
        <DmarcDetails dmarc={data.dmarc} />
        <MxTransportDetails mx={data.mx} />
      </div>

      {history && history.length > 0 && (
        <div
          className="rounded-card overflow-hidden"
          style={{ border: "var(--card-border)", background: "var(--color-surface)" }}
        >
          <div className="px-4 py-3" style={{ borderBottom: "1px solid var(--color-border-subtle)" }}>
            <h3 className="text-sm font-semibold" style={{ color: "var(--color-text-primary)" }}>
              History
            </h3>
          </div>
          <DataTable
            columns={HISTORY_COLUMNS}
            rows={history}
            keyField="id"
            emptyText="No history yet"
          />
        </div>
      )}

    </div>
  );
}
