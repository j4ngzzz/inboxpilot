import { AuthBadge } from "@/components/ui/AuthBadge";
import { PolicyBadge } from "@/components/ui/PolicyBadge";
import type { DnsCheckResponse } from "@/lib/types";

interface AuthBadgeRowProps {
  data: DnsCheckResponse;
  compact?: boolean;
}

export function AuthBadgeRow({ data, compact = false }: AuthBadgeRowProps) {
  return (
    <div className={`flex items-center gap-${compact ? "3" : "4"} flex-wrap`}>
      <AuthBadge label="SPF" valid={data.spf.valid} />
      <AuthBadge label="DKIM" valid={data.dkim[0]?.valid ?? null} />
      <AuthBadge label="DMARC" valid={data.dmarc.valid} />
      {!compact && <PolicyBadge policy={data.dmarc.policy} />}
    </div>
  );
}
