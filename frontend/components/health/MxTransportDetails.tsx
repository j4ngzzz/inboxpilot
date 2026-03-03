import { DnsRecordCard } from "@/components/ui/DnsRecordCard";
import { AuthBadge } from "@/components/ui/AuthBadge";
import type { MxHost } from "@/lib/types";

interface MxTransportDetailsProps {
  mx: MxHost[];
}

export function MxTransportDetails({ mx }: MxTransportDetailsProps) {
  const hasStarttls = mx.some((m) => m.starttls);

  return (
    <DnsRecordCard
      title="MX & Transport Security"
      status={mx.length === 0 ? "warn" : hasStarttls ? "pass" : "fail"}
      summary={`${mx.length} mail server${mx.length !== 1 ? "s" : ""}`}
      defaultOpen
    >
      {mx.length > 0 ? (
        <div className="space-y-2">
          {mx.map((m) => (
            <div
              key={`${m.hostname}-${m.priority}`}
              className="rounded p-3"
              style={{
                background: "var(--color-bg-subtle)",
                border: "1px solid var(--color-border-subtle)",
              }}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-xs font-mono font-medium" style={{ color: "var(--color-text-primary)" }}>
                    {m.hostname}
                  </p>
                  {m.rdns && (
                    <p className="text-xs mt-0.5" style={{ color: "var(--color-text-muted)" }}>
                      rDNS: {m.rdns}
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-2 flex-shrink-0 flex-wrap">
                  <span className="text-xs font-mono" style={{ color: "var(--color-text-muted)" }}>
                    priority {m.priority}
                  </span>
                  <AuthBadge label="STARTTLS" valid={m.starttls} />
                  {m.dnssec !== null && (
                    <AuthBadge label="DNSSEC" valid={m.dnssec} />
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-xs" style={{ color: "var(--color-error)" }}>
          No MX records found. Your domain cannot receive email.
        </p>
      )}
    </DnsRecordCard>
  );
}
