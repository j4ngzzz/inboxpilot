"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { formatDistanceToNow } from "date-fns";
import { ScoreGauge } from "@/components/ui/ScoreGauge";
import { AuthBadge } from "@/components/ui/AuthBadge";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { useDiagnosticLatest } from "@/hooks/useDiagnosticLatest";
import type { DomainEntry } from "@/lib/types";

interface DomainCardProps {
  entry: DomainEntry;
}

export function DomainCard({ entry }: DomainCardProps) {
  const { data, isLoading } = useDiagnosticLatest(entry.domain);

  if (isLoading) {
    return <SkeletonCard lines={3} />;
  }

  const score = data?.overall_score ?? null;
  const factors = data?.score_factors;
  const lastChecked = data?.created_at
    ? formatDistanceToNow(new Date(data.created_at), { addSuffix: true })
    : "Never";

  return (
    <motion.div
      layoutId={entry.domain}
      layout
      initial={{ opacity: 0, scale: 0.97 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.97 }}
      transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
    >
      <Link
        href={`/domains/${entry.domain}`}
        className="block rounded-card p-4 h-full"
        style={{
          background: "var(--color-surface)",
          border: "var(--card-border)",
          boxShadow: "var(--card-shadow)",
          transition: "box-shadow 0.15s ease, border-color 0.15s ease",
          textDecoration: "none",
        }}
        onMouseEnter={(e) => {
          (e.currentTarget as HTMLElement).style.boxShadow =
            "0 4px 16px oklch(0 0 0 / 0.10)";
        }}
        onMouseLeave={(e) => {
          (e.currentTarget as HTMLElement).style.boxShadow = "var(--card-shadow)";
        }}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p
              className="font-mono font-semibold text-sm truncate"
              style={{ color: "var(--color-text-primary)" }}
              title={entry.domain}
            >
              {entry.domain}
            </p>
            <p className="text-xs mt-0.5" style={{ color: "var(--color-text-muted)" }}>
              {lastChecked}
            </p>
          </div>
          <ScoreGauge score={score} size="sm" />
        </div>

        {factors && (
          <div className="flex items-center gap-3 mt-3 flex-wrap">
            <AuthBadge label="SPF" valid={factors.spf.status === "pass"} />
            <AuthBadge label="DKIM" valid={factors.dkim.status === "pass"} />
            <AuthBadge label="DMARC" valid={factors.dmarc.status === "pass"} />
          </div>
        )}

        {!data && (
          <p className="text-xs mt-3" style={{ color: "var(--color-text-muted)" }}>
            No diagnostic run yet
          </p>
        )}
      </Link>
    </motion.div>
  );
}
