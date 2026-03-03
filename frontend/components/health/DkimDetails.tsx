import { DnsRecordCard } from "@/components/ui/DnsRecordCard";
import { AuthBadge } from "@/components/ui/AuthBadge";
import type { DkimResult } from "@/lib/types";

interface DkimDetailsProps {
  dkim: DkimResult[];
}

export function DkimDetails({ dkim }: DkimDetailsProps) {
  const overallValid = dkim.length > 0 && dkim.every((d) => d.valid);

  return (
    <DnsRecordCard
      title="DKIM"
      status={dkim.length === 0 ? "warn" : overallValid ? "pass" : "fail"}
      summary={
        dkim.length > 0
          ? `${dkim.filter((d) => d.valid).length}/${dkim.length} selectors valid`
          : "No selectors"
      }
      defaultOpen
    >
      {dkim.length > 0 ? (
        <div className="space-y-4">
          {dkim.map((d) => (
            <div key={d.selector} className="space-y-2">
              <div className="flex items-center gap-3">
                <AuthBadge label={d.selector} valid={d.valid} />
                <span className="text-xs font-mono" style={{ color: "var(--color-text-muted)" }}>
                  {d.key_type ?? "unknown"} {d.key_bits ? `${d.key_bits}-bit` : ""}
                </span>
              </div>
              {d.record && (
                <code
                  className="block text-xs p-2 rounded overflow-x-auto"
                  style={{
                    background: "var(--color-bg-subtle)",
                    color: "var(--color-text-secondary)",
                    fontFamily: "var(--font-geist-mono, monospace)",
                  }}
                >
                  {d.record}
                </code>
              )}
              {d.errors.map((e, i) => (
                <p key={i} className="text-xs" style={{ color: "var(--color-error)" }}>
                  ✕ {e}
                </p>
              ))}
            </div>
          ))}
        </div>
      ) : (
        <p className="text-xs" style={{ color: "var(--color-text-muted)" }}>
          No DKIM selectors were detected. Configure DKIM signing for your sending domain.
        </p>
      )}
    </DnsRecordCard>
  );
}
