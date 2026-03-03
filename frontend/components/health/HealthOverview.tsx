"use client";

import { HealthScoreRing } from "./HealthScoreRing";
import { StatCard } from "@/components/ui/StatCard";
import { DiagnosticConfigPanel } from "@/components/diagnostic/DiagnosticConfigPanel";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { EmptyState } from "@/components/ui/EmptyState";
import { ChartBar } from "@phosphor-icons/react";
import type { DiagnosticSummaryResponse } from "@/lib/types";

interface HealthOverviewProps {
  domain: string;
  diagnostic: DiagnosticSummaryResponse | undefined;
  isLoading: boolean;
}

export function HealthOverview({ domain, diagnostic, isLoading }: HealthOverviewProps) {
  if (isLoading) {
    return (
      <div className="grid gap-4" style={{ gridTemplateColumns: "auto 1fr" }}>
        <SkeletonCard />
        <div className="grid grid-cols-3 gap-3">
          {[1, 2, 3].map((i) => <SkeletonCard key={i} lines={2} />)}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Score + factors */}
      <div className="grid grid-cols-1 lg:grid-cols-[auto_1fr] gap-6 items-start">
        <div
          className="rounded-card p-6"
          style={{ background: "var(--color-surface)", border: "var(--card-border)" }}
        >
          <HealthScoreRing
            overallScore={diagnostic?.overall_score ?? null}
            factors={diagnostic?.score_factors ?? null}
          />
        </div>

        <div className="space-y-3">
          {diagnostic ? (
            <>
              <div className="grid grid-cols-3 gap-3">
                <StatCard
                  label="Findings"
                  value={diagnostic.findings_count}
                  colorOverride={
                    diagnostic.findings_count > 0
                      ? "var(--color-warning)"
                      : "var(--color-success)"
                  }
                />
                <StatCard
                  label="Blacklist Hits"
                  value={diagnostic.total_blacklist_listings}
                  colorOverride={
                    diagnostic.total_blacklist_listings > 0
                      ? "var(--color-error)"
                      : "var(--color-success)"
                  }
                />
                <StatCard
                  label="AI Score"
                  value={diagnostic.llm_score ?? "--"}
                  unit={diagnostic.llm_score !== null ? "/100" : undefined}
                />
              </div>

              {diagnostic.llm_summary && (
                <div
                  className="rounded-card p-4"
                  style={{
                    background: "var(--color-bg-subtle)",
                    border: "var(--card-border)",
                  }}
                >
                  <p
                    className="text-xs uppercase font-medium mb-2"
                    style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}
                  >
                    AI Summary
                  </p>
                  <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
                    {diagnostic.llm_summary}
                  </p>
                </div>
              )}

              {diagnostic.llm_recommendations && diagnostic.llm_recommendations.length > 0 && (
                <div
                  className="rounded-card p-4"
                  style={{
                    background: "var(--color-bg-subtle)",
                    border: "var(--card-border)",
                  }}
                >
                  <p
                    className="text-xs uppercase font-medium mb-2"
                    style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}
                  >
                    Recommendations
                  </p>
                  <ol className="space-y-1 list-decimal list-inside">
                    {diagnostic.llm_recommendations.map((rec, i) => (
                      <li key={i} className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
                        {rec}
                      </li>
                    ))}
                  </ol>
                </div>
              )}
            </>
          ) : (
            <EmptyState
              icon={<ChartBar size={36} />}
              title="No diagnostic run yet"
              description="Run a full diagnostic to see detailed scores and AI recommendations."
            />
          )}
        </div>
      </div>

      {/* Diagnostic config panel */}
      <DiagnosticConfigPanel domain={domain} />
    </div>
  );
}
