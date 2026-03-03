"use client";

import { useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle, Warning, ArrowRight } from "@phosphor-icons/react";
import { ProgressTracker } from "@/components/diagnostic/ProgressTracker";
import { ErrorAlert } from "@/components/ui/ErrorAlert";
import { useDiagnosticWebSocket } from "@/hooks/useDiagnosticWebSocket";
import { useTriggerDiagnostic } from "@/hooks/useTriggerDiagnostic";
import { useAppStore } from "@/lib/store";

export default function DiagnosticProgressPage() {
  const params = useParams<{ taskId: string }>();
  const router = useRouter();
  const { activeDiagnostic } = useAppStore();

  const taskId = params.taskId;
  const domain = activeDiagnostic?.taskId === taskId
    ? activeDiagnostic.domain
    : "your domain";

  const wsState = useDiagnosticWebSocket(taskId);
  const { mutate: retrigger, isPending: isRetrying } = useTriggerDiagnostic();

  // Navigation guard — warn before leaving while running
  useEffect(() => {
    if (!wsState.isComplete && !wsState.isFailed && !wsState.isTimedOut) {
      const handler = (e: BeforeUnloadEvent) => {
        e.preventDefault();
        e.returnValue = "";
      };
      window.addEventListener("beforeunload", handler);
      return () => window.removeEventListener("beforeunload", handler);
    }
  }, [wsState.isComplete, wsState.isFailed, wsState.isTimedOut]);

  const handleViewResults = () => {
    router.push(`/domains/${domain}`);
  };

  const handleRetry = () => {
    if (domain !== "your domain") {
      retrigger({ domain });
    }
  };

  return (
    <div className="page-container py-8 max-w-2xl mx-auto">
      <div className="space-y-6">
        {/* Header */}
        <div>
          <h1
            style={{
              fontSize: "var(--text-2xl)",
              fontWeight: 700,
              letterSpacing: "-0.02em",
              color: "var(--color-text-primary)",
            }}
          >
            Running Diagnostic
          </h1>
          <p className="mt-1 text-sm font-mono" style={{ color: "var(--color-text-muted)" }}>
            {domain}
          </p>
        </div>

        {/* Timeout warning */}
        {wsState.isTimedOut && !wsState.isComplete && !wsState.isFailed && (
          <div
            className="rounded-card p-4 flex items-start gap-3"
            style={{ background: "var(--color-warning-subtle)", border: "1px solid var(--color-warning)" }}
          >
            <Warning weight="fill" size={18} style={{ color: "var(--color-warning)", flexShrink: 0, marginTop: 2 }} />
            <div>
              <p className="text-sm font-medium" style={{ color: "var(--color-text-primary)" }}>
                Connection timeout
              </p>
              <p className="text-xs mt-0.5" style={{ color: "var(--color-text-secondary)" }}>
                No updates received for 60 seconds. The diagnostic may still be running.
              </p>
            </div>
          </div>
        )}

        {/* Progress tracker */}
        <ProgressTracker state={wsState} domain={domain} />

        {/* Terminal state actions */}
        {wsState.isComplete && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
            className="flex justify-center"
          >
            <button
              onClick={handleViewResults}
              className="btn-interactive flex items-center gap-2 px-6 py-3 rounded text-sm font-semibold"
              style={{
                background: "var(--btn-primary-bg)",
                color: "var(--btn-primary-text)",
                boxShadow: "var(--btn-shadow)",
              }}
            >
              <CheckCircle weight="fill" size={16} aria-hidden="true" />
              View Results
              <ArrowRight size={16} aria-hidden="true" />
            </button>
          </motion.div>
        )}

        {wsState.isFailed && (
          <div className="space-y-3">
            <ErrorAlert
              message="The diagnostic encountered an error. You can retry or view any partial results."
              dismissible={false}
            />
            <div className="flex gap-3">
              <button
                onClick={handleRetry}
                disabled={isRetrying || domain === "your domain"}
                className="btn-interactive flex items-center gap-2 px-4 py-2 rounded text-sm font-medium"
                style={{
                  background: "var(--btn-primary-bg)",
                  color: "var(--btn-primary-text)",
                  boxShadow: "var(--btn-shadow)",
                  opacity: isRetrying ? 0.6 : 1,
                }}
              >
                {isRetrying ? "Retrying…" : "Retry Diagnostic"}
              </button>
              <button
                onClick={handleViewResults}
                className="btn-interactive flex items-center gap-2 px-4 py-2 rounded text-sm font-medium"
                style={{
                  background: "var(--color-bg-subtle)",
                  color: "var(--color-text-secondary)",
                  border: "var(--card-border)",
                }}
              >
                View partial results
              </button>
            </div>
          </div>
        )}

        {/* Task ID for debugging */}
        <p className="text-xs font-mono" style={{ color: "var(--color-border)" }}>
          task: {taskId}
        </p>
      </div>
    </div>
  );
}
