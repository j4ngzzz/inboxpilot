"use client";

import { StepProgress } from "@/components/ui/StepProgress";
import { ScoreBreakdown } from "./ScoreBreakdown";
import { STEP_ORDER, STEP_LABELS } from "@/lib/constants";
import type { DiagnosticWSState } from "@/hooks/useDiagnosticWebSocket";

interface ProgressTrackerProps {
  state: DiagnosticWSState;
  domain: string;
}

export function ProgressTracker({ state, domain }: ProgressTrackerProps) {
  const { progress, steps, latestDetail, isComplete, isFailed, isTimedOut, completionData } = state;

  return (
    <div className="space-y-6">
      {/* Progress bar */}
      <div
        className="rounded-full overflow-hidden"
        style={{
          background: "var(--color-bg-subtle)",
          height: 6,
          border: "1px solid var(--color-border-subtle)",
        }}
        role="progressbar"
        aria-valuenow={progress}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Diagnostic progress"
      >
        <div
          style={{
            height: "100%",
            width: `${progress}%`,
            background: isComplete
              ? "var(--color-success)"
              : isFailed
                ? "var(--color-error)"
                : "var(--color-brand)",
            transition: "width 0.4s ease",
            borderRadius: "inherit",
          }}
        />
      </div>

      {/* Latest detail message */}
      <p
        className="text-sm"
        style={{ color: "var(--color-text-muted)", minHeight: "1.4em" }}
        aria-live="polite"
      >
        {isTimedOut
          ? "Connection is taking longer than expected…"
          : isFailed
            ? "Diagnostic failed"
            : isComplete
              ? `Complete — ${domain}`
              : latestDetail || "Connecting…"}
      </p>

      {/* Step checklist */}
      <div
        className="rounded-card p-4 space-y-1"
        style={{ background: "var(--color-surface)", border: "var(--card-border)" }}
      >
        {STEP_ORDER.map((stepName) => {
          const step = steps[stepName];
          return (
            <StepProgress
              key={stepName}
              label={STEP_LABELS[stepName]}
              status={step.status}
              detail={step.status === "failed" ? step.detail : undefined}
            />
          );
        })}
      </div>

      {/* Completion score breakdown */}
      {isComplete && completionData && (
        <div
          className="rounded-card p-6"
          style={{ background: "var(--color-surface)", border: "var(--card-border)" }}
        >
          <h3
            className="text-sm font-semibold mb-4 text-center"
            style={{ color: "var(--color-text-primary)" }}
          >
            Diagnostic Complete
          </h3>
          <ScoreBreakdown
            overallScore={completionData.overall_score}
            factors={completionData.score_factors}
          />
        </div>
      )}
    </div>
  );
}
