"use client";

import { CheckCircle, XCircle, Circle } from "@phosphor-icons/react";
import { motion } from "framer-motion";
import type { DiagnosticStepStatus } from "@/lib/types";

interface StepProgressProps {
  label: string;
  status: DiagnosticStepStatus;
  detail?: string;
}

export function StepProgress({ label, status, detail }: StepProgressProps) {
  return (
    <div className="flex items-start gap-3 py-2">
      <div className="flex-shrink-0 mt-0.5">
        {status === "complete" && (
          <CheckCircle
            weight="fill"
            size={18}
            style={{ color: "var(--color-success)" }}
          />
        )}
        {status === "failed" && (
          <XCircle
            weight="fill"
            size={18}
            style={{ color: "var(--color-error)" }}
          />
        )}
        {status === "running" && (
          <motion.span
            animate={{ rotate: 360 }}
            transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
            className="inline-block"
            style={{ color: "var(--color-brand)" }}
          >
            <Circle size={18} weight="bold" />
          </motion.span>
        )}
        {(status === "pending" || status === "skipped") && (
          <Circle
            size={18}
            style={{
              color:
                status === "skipped"
                  ? "var(--color-text-muted)"
                  : "var(--color-border)",
            }}
          />
        )}
      </div>
      <div className="flex-1 min-w-0">
        <span
          className="text-sm font-medium"
          style={{
            color:
              status === "pending" || status === "skipped"
                ? "var(--color-text-muted)"
                : "var(--color-text-primary)",
          }}
        >
          {label}
        </span>
        {status === "failed" && detail && (
          <p
            className="text-xs mt-0.5"
            style={{ color: "var(--color-error)", maxWidth: "65ch" }}
          >
            {detail}
          </p>
        )}
        {status === "running" && detail && (
          <p
            className="text-xs mt-0.5"
            style={{ color: "var(--color-text-muted)", maxWidth: "65ch" }}
          >
            {detail}
          </p>
        )}
      </div>
    </div>
  );
}
