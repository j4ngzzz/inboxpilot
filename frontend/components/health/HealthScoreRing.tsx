import { ScoreGauge } from "@/components/ui/ScoreGauge";
import type { HealthScoreFactors } from "@/lib/types";

interface HealthScoreRingProps {
  overallScore: number | null;
  factors: HealthScoreFactors | null;
}

const FACTOR_LABELS: Array<{ key: keyof HealthScoreFactors; label: string }> = [
  { key: "spf",             label: "SPF" },
  { key: "dkim",            label: "DKIM" },
  { key: "dmarc",           label: "DMARC" },
  { key: "blacklist",       label: "Blacklist" },
  { key: "inbox_placement", label: "Inbox" },
  { key: "spam_score",      label: "Spam" },
];

export function HealthScoreRing({ overallScore, factors }: HealthScoreRingProps) {
  return (
    <div className="flex flex-col items-center gap-6">
      <ScoreGauge score={overallScore} size="lg" label="Overall" />

      {factors && (
        <div
          className="grid gap-4"
          style={{ gridTemplateColumns: "repeat(3, auto)" }}
        >
          {FACTOR_LABELS.map(({ key, label }) => (
            <ScoreGauge
              key={key}
              score={factors[key]?.score ?? null}
              size="sm"
              label={label}
            />
          ))}
        </div>
      )}
    </div>
  );
}
