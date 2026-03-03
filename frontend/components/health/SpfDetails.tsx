import { DnsRecordCard } from "@/components/ui/DnsRecordCard";
import type { SpfResult } from "@/lib/types";

interface SpfDetailsProps {
  spf: SpfResult;
}

export function SpfDetails({ spf }: SpfDetailsProps) {
  return (
    <DnsRecordCard
      title="SPF"
      status={spf.valid ? "pass" : spf.record ? "fail" : "warn"}
      summary={spf.record ? `${spf.mechanisms.length} mechanism(s)` : "No record"}
      defaultOpen
    >
      {spf.record ? (
        <div className="space-y-3">
          <code
            className="block text-xs p-3 rounded overflow-x-auto"
            style={{
              background: "var(--color-bg-subtle)",
              color: "var(--color-text-secondary)",
              fontFamily: "var(--font-geist-mono, monospace)",
              lineHeight: 1.6,
            }}
          >
            {spf.record}
          </code>

          {spf.mechanisms.length > 0 && (
            <div>
              <p className="text-xs uppercase font-medium mb-1" style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}>
                Mechanisms
              </p>
              <div className="flex flex-wrap gap-1">
                {spf.mechanisms.map((m) => (
                  <span
                    key={m}
                    className="px-2 py-0.5 rounded text-xs font-mono"
                    style={{ background: "var(--color-bg-subtle)", color: "var(--color-text-secondary)", border: "1px solid var(--color-border-subtle)" }}
                  >
                    {m}
                  </span>
                ))}
              </div>
            </div>
          )}

          {spf.all_mechanism && (
            <p className="text-xs" style={{ color: "var(--color-text-muted)" }}>
              All mechanism: <span className="font-mono">{spf.all_mechanism}</span>
            </p>
          )}

          {spf.warnings.map((w, i) => (
            <p key={i} className="text-xs" style={{ color: "var(--color-warning)" }}>⚠ {w}</p>
          ))}
          {spf.errors.map((e, i) => (
            <p key={i} className="text-xs" style={{ color: "var(--color-error)" }}>✕ {e}</p>
          ))}
        </div>
      ) : (
        <p className="text-xs" style={{ color: "var(--color-error)" }}>
          No SPF record found. Add a TXT record to your DNS to authenticate sending servers.
        </p>
      )}
    </DnsRecordCard>
  );
}
