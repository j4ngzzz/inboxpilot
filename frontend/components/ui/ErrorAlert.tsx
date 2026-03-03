"use client";

import { useState } from "react";
import { X, WarningCircle } from "@phosphor-icons/react";

interface ErrorAlertProps {
  message: string;
  dismissible?: boolean;
}

export function ErrorAlert({ message, dismissible = true }: ErrorAlertProps) {
  const [dismissed, setDismissed] = useState(false);

  if (dismissed) return null;

  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-card px-4 py-3"
      style={{
        background: "var(--color-error-subtle)",
        border: "1px solid var(--color-error)",
      }}
    >
      <WarningCircle
        weight="fill"
        size={18}
        className="flex-shrink-0 mt-0.5"
        style={{ color: "var(--color-error)" }}
        aria-hidden="true"
      />
      <p
        className="flex-1 text-sm"
        style={{ color: "var(--color-text-primary)", maxWidth: "65ch" }}
      >
        {message}
      </p>
      {dismissible && (
        <button
          onClick={() => setDismissed(true)}
          className="flex-shrink-0"
          aria-label="Dismiss error"
          style={{ color: "var(--color-text-muted)" }}
        >
          <X size={16} aria-hidden="true" />
        </button>
      )}
    </div>
  );
}
