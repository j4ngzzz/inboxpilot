"use client";

import { useState, useId } from "react";
import { CaretDown } from "@phosphor-icons/react";
import { AnimatePresence, motion } from "framer-motion";

interface DnsRecordCardProps {
  title: string;
  status?: "pass" | "fail" | "warn" | "unknown";
  summary?: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}

const STATUS_COLOR = {
  pass:    "var(--color-success)",
  fail:    "var(--color-error)",
  warn:    "var(--color-warning)",
  unknown: "var(--color-text-muted)",
};

export function DnsRecordCard({
  title,
  status = "unknown",
  summary,
  children,
  defaultOpen = false,
}: DnsRecordCardProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const contentId = useId();

  return (
    <div
      className="rounded-card overflow-hidden"
      style={{
        border: "var(--card-border)",
        background: "var(--color-surface)",
      }}
    >
      <button
        className="w-full flex items-center justify-between px-4 py-3 text-left"
        aria-expanded={isOpen}
        aria-controls={contentId}
        onClick={() => setIsOpen((v) => !v)}
        style={{ background: "transparent" }}
      >
        <div className="flex items-center gap-3 min-w-0">
          <span
            className="inline-block w-2 h-2 rounded-full flex-shrink-0"
            style={{ background: STATUS_COLOR[status] }}
            aria-hidden="true"
          />
          <span className="font-medium text-sm" style={{ color: "var(--color-text-primary)" }}>
            {title}
          </span>
          {summary && (
            <span
              className="text-xs truncate"
              style={{ color: "var(--color-text-muted)", maxWidth: "200px" }}
            >
              {summary}
            </span>
          )}
        </div>
        <motion.span
          animate={{ rotate: isOpen ? 180 : 0 }}
          transition={{ duration: 0.2 }}
          style={{ color: "var(--color-text-muted)", flexShrink: 0 }}
        >
          <CaretDown size={16} aria-hidden="true" />
        </motion.span>
      </button>

      <AnimatePresence initial={false}>
        {isOpen && (
          <motion.div
            id={contentId}
            key="content"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
            style={{ overflow: "hidden" }}
          >
            <div
              className="px-4 pb-4"
              style={{
                borderTop: "1px solid var(--color-border-subtle)",
                paddingTop: "0.75rem",
              }}
            >
              {children}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
