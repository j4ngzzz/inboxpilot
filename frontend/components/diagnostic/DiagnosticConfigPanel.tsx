"use client";

import { useState, type FormEvent } from "react";
import { CaretDown, Play } from "@phosphor-icons/react";
import { AnimatePresence, motion } from "framer-motion";
import { ErrorAlert } from "@/components/ui/ErrorAlert";
import { useTriggerDiagnostic } from "@/hooks/useTriggerDiagnostic";
import type { DiagnosticRequest } from "@/lib/types";

interface DiagnosticConfigPanelProps {
  domain: string;
}

export function DiagnosticConfigPanel({ domain }: DiagnosticConfigPanelProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [includeInbox, setIncludeInbox] = useState(true);
  const [includeSpam, setIncludeSpam] = useState(true);
  const [fromAddress, setFromAddress] = useState("");
  const [subject, setSubject] = useState("");
  const [htmlBody, setHtmlBody] = useState("");

  const { mutate, isPending, error } = useTriggerDiagnostic();

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const req: Omit<DiagnosticRequest, "user_id"> = {
      domain,
      include_inbox_test: includeInbox,
      include_spam_check: includeSpam,
      ...(includeInbox || includeSpam
        ? {
            from_address: fromAddress || undefined,
            subject: subject || undefined,
            html_body: htmlBody || undefined,
          }
        : {}),
    };
    mutate(req);
  };

  return (
    <div
      className="rounded-card overflow-hidden"
      style={{ border: "var(--card-border)", background: "var(--color-surface)" }}
    >
      <button
        className="w-full flex items-center justify-between px-4 py-3"
        onClick={() => setIsExpanded((v) => !v)}
        aria-expanded={isExpanded}
        style={{ background: "transparent", textAlign: "left" }}
      >
        <span className="text-sm font-medium" style={{ color: "var(--color-text-primary)" }}>
          Configure & Run Full Diagnostic
        </span>
        <div className="flex items-center gap-2">
          <motion.span
            animate={{ rotate: isExpanded ? 180 : 0 }}
            transition={{ duration: 0.2 }}
            style={{ color: "var(--color-text-muted)" }}
          >
            <CaretDown size={16} aria-hidden="true" />
          </motion.span>
        </div>
      </button>

      <AnimatePresence initial={false}>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
            style={{ overflow: "hidden" }}
          >
            <form
              onSubmit={handleSubmit}
              className="px-4 pb-4 space-y-4"
              style={{ borderTop: "1px solid var(--color-border-subtle)", paddingTop: "1rem" }}
            >
              {error && (
                <ErrorAlert message={(error as Error).message} dismissible={false} />
              )}

              {/* Toggles */}
              <div className="space-y-2">
                <p className="text-xs uppercase font-medium" style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}>
                  Include in diagnostic
                </p>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={includeInbox}
                    onChange={(e) => setIncludeInbox(e.target.checked)}
                    className="rounded"
                    style={{ accentColor: "var(--color-brand)" }}
                  />
                  <span className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
                    Inbox placement testing (Gmail, Outlook, Yahoo)
                  </span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={includeSpam}
                    onChange={(e) => setIncludeSpam(e.target.checked)}
                    className="rounded"
                    style={{ accentColor: "var(--color-brand)" }}
                  />
                  <span className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
                    Spam score analysis (SpamAssassin)
                  </span>
                </label>
              </div>

              {/* Optional email content fields */}
              {(includeInbox || includeSpam) && (
                <div className="space-y-3">
                  <p className="text-xs uppercase font-medium" style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}>
                    Test email content (optional)
                  </p>
                  <div className="space-y-2">
                    <label className="block">
                      <span className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
                        From address
                      </span>
                      <input
                        type="email"
                        value={fromAddress}
                        onChange={(e) => setFromAddress(e.target.value)}
                        placeholder={`noreply@${domain}`}
                        className="mt-1 block w-full px-3 py-2 text-sm rounded font-mono"
                        style={{
                          background: "var(--color-bg-subtle)",
                          border: "var(--input-border)",
                          color: "var(--color-text-primary)",
                          outline: "none",
                        }}
                      />
                    </label>
                    <label className="block">
                      <span className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
                        Subject
                      </span>
                      <input
                        type="text"
                        value={subject}
                        onChange={(e) => setSubject(e.target.value)}
                        placeholder="Test email from InboxPilot"
                        className="mt-1 block w-full px-3 py-2 text-sm rounded"
                        style={{
                          background: "var(--color-bg-subtle)",
                          border: "var(--input-border)",
                          color: "var(--color-text-primary)",
                          outline: "none",
                        }}
                      />
                    </label>
                    <label className="block">
                      <span className="text-xs" style={{ color: "var(--color-text-secondary)" }}>
                        HTML body
                      </span>
                      <textarea
                        value={htmlBody}
                        onChange={(e) => setHtmlBody(e.target.value)}
                        rows={4}
                        placeholder="<p>Hello, this is a test email.</p>"
                        className="mt-1 block w-full px-3 py-2 text-xs rounded font-mono"
                        style={{
                          background: "var(--color-bg-subtle)",
                          border: "var(--input-border)",
                          color: "var(--color-text-primary)",
                          outline: "none",
                          resize: "vertical",
                        }}
                      />
                    </label>
                  </div>
                </div>
              )}

              <button
                type="submit"
                disabled={isPending}
                className="btn-interactive flex items-center gap-2 px-4 py-2.5 rounded text-sm font-semibold w-full justify-center"
                style={{
                  background: "var(--btn-primary-bg)",
                  color: "var(--btn-primary-text)",
                  boxShadow: "var(--btn-shadow)",
                  opacity: isPending ? 0.6 : 1,
                  cursor: isPending ? "not-allowed" : "pointer",
                }}
              >
                <Play size={14} weight="fill" aria-hidden="true" />
                {isPending ? "Starting…" : "Start Diagnostic"}
              </button>
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
