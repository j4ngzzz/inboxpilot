import { ScoreGauge } from "@/components/ui/ScoreGauge";
import type { HealthScoreFactors } from "@/lib/types";

interface ScoreBreakdownProps {
  overallScore: number;
  factors: HealthScoreFactors;
}

const FACTOR_KEYS: Array<{ key: keyof HealthScoreFactors; label: string }> = [
  { key: "spf",             label: "SPF" },
  { key: "dkim",            label: "DKIM" },
  { key: "dmarc",           label: "DMARC" },
  { key: "blacklist",       label: "Blacklist" },
  { key: "inbox_placement", label: "Inbox" },
  { key: "spam_score",      label: "Spam" },
];

export function ScoreBreakdown({ overallScore, factors }: ScoreBreakdownProps) {
  return (
    <div className="flex flex-col items-center gap-6">
      <ScoreGauge score={overallScore} size="lg" label="Overall Score" />
      <div
        className="grid gap-4"
        style={{ gridTemplateColumns: "repeat(3, auto)" }}
      >
        {FACTOR_KEYS.map(({ key, label }) => (
          <ScoreGauge
            key={key}
            score={factors[key]?.score ?? null}
            size="sm"
            label={label}
          />
        ))}
      </div>
    </div>
  );
}
