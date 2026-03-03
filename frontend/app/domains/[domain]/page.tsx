"use client";

import { useState, useId } from "react";
import { useParams } from "next/navigation";
import { HealthOverview } from "@/components/health/HealthOverview";
import { DnsRecordsTab } from "@/components/health/DnsRecordsTab";
import { DmarcReportsTab } from "@/components/dmarc/DmarcReportsTab";
import { useHealthCheck } from "@/hooks/useHealthCheck";
import { useDiagnosticLatest } from "@/hooks/useDiagnosticLatest";
import { useAppStore } from "@/lib/store";

const TABS = [
  { id: "overview", label: "Health Overview" },
  { id: "dns",      label: "DNS Records" },
  { id: "dmarc",    label: "DMARC Reports" },
] as const;

type TabId = (typeof TABS)[number]["id"];

export default function DomainDetailPage() {
  const params = useParams<{ domain: string }>();
  const domain = decodeURIComponent(params.domain);
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const panelId = useId();

  const healthQuery = useHealthCheck(domain);
  const diagnosticQuery = useDiagnosticLatest(domain);

  const { domains } = useAppStore();
  const domainEntry = domains.find((d) => d.domain === domain);

  // If health check 404s the domain simply doesn't exist
  if (healthQuery.isError && !healthQuery.data) {
    // Show a useful page rather than hard 404
  }

  return (
    <div className="page-container py-8 space-y-6">
      {/* Header */}
      <div>
        <h1
          style={{
            fontSize: "var(--text-2xl)",
            fontWeight: 700,
            letterSpacing: "-0.02em",
            color: "var(--color-text-primary)",
            fontFamily: "var(--font-geist-mono)",
          }}
        >
          {domain}
        </h1>
        <p className="text-sm mt-1" style={{ color: "var(--color-text-muted)" }}>
          Email deliverability analysis
        </p>
      </div>

      {/* Tab bar */}
      <div
        role="tablist"
        aria-label="Domain detail sections"
        className="flex gap-1 p-1 rounded-card w-fit"
        style={{
          background: "var(--color-bg-subtle)",
          border: "var(--card-border)",
        }}
      >
        {TABS.map((tab) => (
          <button
            key={tab.id}
            role="tab"
            aria-selected={activeTab === tab.id}
            aria-controls={`${panelId}-${tab.id}`}
            id={`${panelId}-tab-${tab.id}`}
            onClick={() => setActiveTab(tab.id)}
            className="px-4 py-1.5 rounded text-sm font-medium transition-colors"
            style={{
              background:
                activeTab === tab.id ? "var(--color-surface)" : "transparent",
              color:
                activeTab === tab.id
                  ? "var(--color-text-primary)"
                  : "var(--color-text-muted)",
              boxShadow:
                activeTab === tab.id ? "var(--card-shadow)" : "none",
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab panels */}
      {TABS.map((tab) => (
        <div
          key={tab.id}
          role="tabpanel"
          id={`${panelId}-${tab.id}`}
          aria-labelledby={`${panelId}-tab-${tab.id}`}
          hidden={activeTab !== tab.id}
        >
          {tab.id === "overview" && (
            <HealthOverview
              domain={domain}
              diagnostic={diagnosticQuery.data}
              isLoading={diagnosticQuery.isLoading}
            />
          )}
          {tab.id === "dns" && (
            <DnsRecordsTab domain={domain} />
          )}
          {tab.id === "dmarc" && (
            <DmarcReportsTab domainId={domainEntry?.domainId ?? null} />
          )}
        </div>
      ))}
    </div>
  );
}
