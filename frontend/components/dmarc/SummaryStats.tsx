import { StatCard } from "@/components/ui/StatCard";
import { getScoreColor } from "@/lib/constants";
import type { DmarcSummaryResponse } from "@/lib/types";

interface SummaryStatsProps {
  summary: DmarcSummaryResponse;
}

export function SummaryStats({ summary }: SummaryStatsProps) {
  const passRatePct = Math.round(summary.pass_rate * 100);
  const scoreColor = getScoreColor(passRatePct);
  const colorMap = {
    success: "var(--color-success)",
    warning: "var(--color-warning)",
    error:   "var(--color-error)",
    unknown: "var(--color-text-muted)",
  };

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <StatCard label="Reports" value={summary.total_reports} />
      <StatCard label="Messages" value={summary.total_messages.toLocaleString()} />
      <StatCard
        label="Pass Rate"
        value={`${passRatePct}%`}
        colorOverride={colorMap[scoreColor]}
      />
      <StatCard
        label="Failures"
        value={summary.fail_count.toLocaleString()}
        colorOverride={
          summary.fail_count > 0 ? "var(--color-error)" : "var(--color-success)"
        }
      />
    </div>
  );
}
