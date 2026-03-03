import { DnsRecordCard } from "@/components/ui/DnsRecordCard";
import { PolicyBadge } from "@/components/ui/PolicyBadge";
import type { DmarcResult } from "@/lib/types";

interface DmarcDetailsProps {
  dmarc: DmarcResult;
}

export function DmarcDetails({ dmarc }: DmarcDetailsProps) {
  return (
    <DnsRecordCard
      title="DMARC"
      status={dmarc.valid ? "pass" : dmarc.record ? "fail" : "warn"}
      summary={dmarc.record ? `Policy: ${dmarc.policy ?? "none"}` : "No record"}
      defaultOpen
    >
      {dmarc.record ? (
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
            {dmarc.record}
          </code>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div>
              <span style={{ color: "var(--color-text-muted)" }}>Policy: </span>
              <PolicyBadge policy={dmarc.policy} />
            </div>
            {dmarc.pct !== null && (
              <div>
                <span style={{ color: "var(--color-text-muted)" }}>Coverage: </span>
                <span className="font-mono" style={{ color: "var(--color-text-secondary)" }}>{dmarc.pct}%</span>
              </div>
            )}
            {dmarc.adkim && (
              <div>
                <span style={{ color: "var(--color-text-muted)" }}>DKIM align: </span>
                <span className="font-mono" style={{ color: "var(--color-text-secondary)" }}>{dmarc.adkim}</span>
              </div>
            )}
            {dmarc.aspf && (
              <div>
                <span style={{ color: "var(--color-text-muted)" }}>SPF align: </span>
                <span className="font-mono" style={{ color: "var(--color-text-secondary)" }}>{dmarc.aspf}</span>
              </div>
            )}
          </div>

          {dmarc.rua.length > 0 && (
            <div>
              <p className="text-xs uppercase font-medium mb-1" style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}>
                Aggregate reports (rua)
              </p>
              {dmarc.rua.map((r) => (
                <p key={r} className="text-xs font-mono" style={{ color: "var(--color-text-secondary)" }}>{r}</p>
              ))}
            </div>
          )}

          {dmarc.errors.map((e, i) => (
            <p key={i} className="text-xs" style={{ color: "var(--color-error)" }}>✕ {e}</p>
          ))}
        </div>
      ) : (
        <p className="text-xs" style={{ color: "var(--color-error)" }}>
          No DMARC record found. Add a TXT record at _dmarc.yourdomain.com.
        </p>
      )}
    </DnsRecordCard>
  );
}
