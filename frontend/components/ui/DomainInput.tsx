"use client";

import { useState, type FormEvent } from "react";
import { ArrowRight } from "@phosphor-icons/react";
import { DOMAIN_REGEX } from "@/lib/constants";

interface DomainInputProps {
  onSubmit: (domain: string) => void;
  isLoading?: boolean;
  placeholder?: string;
  buttonLabel?: string;
}

export function DomainInput({
  onSubmit,
  isLoading = false,
  placeholder = "yourdomain.com",
  buttonLabel = "Check",
}: DomainInputProps) {
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const domain = value.trim().toLowerCase().replace(/^https?:\/\//, "").replace(/\/$/, "");
    if (!DOMAIN_REGEX.test(domain)) {
      setError("Enter a valid domain (e.g. yourdomain.com)");
      return;
    }
    setError(null);
    onSubmit(domain);
  };

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="flex gap-2 items-start">
        <div className="flex-1 min-w-0">
          <input
            type="text"
            value={value}
            onChange={(e) => {
              setValue(e.target.value);
              if (error) setError(null);
            }}
            placeholder={placeholder}
            disabled={isLoading}
            aria-label="Domain name"
            aria-invalid={!!error}
            aria-describedby={error ? "domain-error" : undefined}
            className="w-full px-4 py-2.5 text-sm font-mono rounded"
            style={{
              background: "var(--color-surface)",
              border: error ? "1px solid var(--color-error)" : "var(--input-border)",
              color: "var(--color-text-primary)",
              outline: "none",
              boxShadow: "none",
            }}
            onFocus={(e) => {
              e.target.style.boxShadow = error
                ? "0 0 0 3px var(--color-error-subtle)"
                : "var(--input-focus-ring)";
            }}
            onBlur={(e) => {
              e.target.style.boxShadow = "none";
            }}
          />
          {error && (
            <p
              id="domain-error"
              className="text-xs mt-1"
              style={{ color: "var(--color-error)" }}
            >
              {error}
            </p>
          )}
        </div>
        <button
          type="submit"
          disabled={isLoading || !value.trim()}
          className="btn-interactive flex items-center gap-2 px-4 py-2.5 rounded text-sm font-medium flex-shrink-0"
          style={{
            background: "var(--btn-primary-bg)",
            color: "var(--btn-primary-text)",
            boxShadow: "var(--btn-shadow)",
            opacity: isLoading || !value.trim() ? 0.6 : 1,
            cursor: isLoading || !value.trim() ? "not-allowed" : "pointer",
            whiteSpace: "nowrap",
          }}
        >
          {isLoading ? (
            <span
              className="animate-spin-fast inline-block w-4 h-4 rounded-full border-2"
              style={{
                borderColor: "rgba(255,255,255,0.3)",
                borderTopColor: "white",
              }}
              aria-hidden="true"
            />
          ) : (
            <ArrowRight size={16} aria-hidden="true" />
          )}
          {buttonLabel}
        </button>
      </div>

    </form>
  );
}
