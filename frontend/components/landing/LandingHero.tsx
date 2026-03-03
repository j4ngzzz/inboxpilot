"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { DomainInput } from "@/components/ui/DomainInput";
import { HealthResults } from "./HealthResults";
import { useRegisterDomain } from "@/hooks/useRegisterDomain";
import { useHealthCheck } from "@/hooks/useHealthCheck";
import { ScoreGauge } from "@/components/ui/ScoreGauge";

export function LandingHero() {
  const router = useRouter();
  const [activeDomain, setActiveDomain] = useState<string | null>(null);

  const registerMutation = useRegisterDomain();
  const healthQuery = useHealthCheck(activeDomain);

  const isLoading = registerMutation.isPending || healthQuery.isLoading;

  const handleDomainSubmit = useCallback(
    async (domain: string) => {
      setActiveDomain(domain);
      try {
        await registerMutation.mutateAsync(domain);
      } catch {
        // 409 = already exists, continue
      }
    },
    [registerMutation]
  );

  const handleRunDiagnostic = useCallback(() => {
    if (activeDomain) {
      router.push(`/domains/${activeDomain}`);
    }
  }, [activeDomain, router]);

  return (
    <section
      className="grain relative min-h-[100dvh] flex items-center"
      style={{ background: "var(--color-bg)" }}
    >
      <div className="page-container w-full py-16">
        <div className="grid items-center gap-12 grid-cols-1 lg:grid-cols-[1.2fr_0.8fr]">
          {/* Left — headline + input */}
          <div className="space-y-8">
            <div className="space-y-4">
              <div
                className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-mono uppercase"
                style={{
                  background: "var(--color-brand-subtle)",
                  color: "var(--color-brand)",
                  letterSpacing: "0.08em",
                  border: "1px solid var(--color-brand-subtle)",
                }}
              >
                Email Deliverability Diagnostics
              </div>

              <h1
                style={{
                  fontSize: "var(--text-hero)",
                  fontWeight: 800,
                  letterSpacing: "-0.03em",
                  lineHeight: 0.95,
                  color: "var(--color-text-primary)",
                }}
              >
                See where your
                <br />
                emails actually
                <br />
                <span style={{ color: "var(--color-brand)" }}>land.</span>
              </h1>

              <p
                className="text-lg"
                style={{
                  color: "var(--color-text-secondary)",
                  maxWidth: "42ch",
                  lineHeight: 1.5,
                }}
              >
                Check SPF, DKIM, DMARC, blacklists, and inbox placement in seconds.
                Get plain-English fixes from AI.
              </p>
            </div>

            <div className="max-w-md">
              <DomainInput
                onSubmit={handleDomainSubmit}
                isLoading={isLoading}
                placeholder="yourdomain.com"
                buttonLabel="Check domain"
              />
            </div>

            {/* Inline results */}
            {activeDomain && (
              <HealthResults
                domain={activeDomain}
                query={healthQuery}
                onRunDiagnostic={handleRunDiagnostic}
              />
            )}
          </div>

          {/* Right — abstract score preview */}
          <div
            className="hidden lg:flex items-center justify-center"
            aria-hidden="true"
          >
            <div className="relative">
              <div
                className="rounded-card p-8 space-y-6"
                style={{
                  background: "var(--color-surface)",
                  border: "var(--card-border)",
                  boxShadow: "0 8px 32px oklch(0 0 0 / 0.08)",
                  minWidth: 280,
                }}
              >
                <div className="flex justify-between items-start">
                  <div>
                    <p
                      className="text-xs uppercase font-mono"
                      style={{ color: "var(--color-text-muted)", letterSpacing: "0.08em" }}
                    >
                      Domain score
                    </p>
                    <p
                      className="text-sm font-mono mt-0.5"
                      style={{ color: "var(--color-text-secondary)" }}
                    >
                      {activeDomain ?? "yourdomain.com"}
                    </p>
                  </div>
                  <ScoreGauge
                    score={
                      healthQuery.data
                        ? healthQuery.data.dmarc.valid &&
                          healthQuery.data.spf.valid
                          ? 82
                          : 41
                        : null
                    }
                    size="md"
                  />
                </div>

                <div className="space-y-2">
                  {[
                    { label: "SPF", value: healthQuery.data?.spf.valid },
                    { label: "DKIM", value: healthQuery.data?.dkim[0]?.valid },
                    { label: "DMARC", value: healthQuery.data?.dmarc.valid },
                  ].map(({ label, value }) => (
                    <div
                      key={label}
                      className="flex items-center justify-between py-1.5"
                      style={{ borderBottom: "1px solid var(--color-border-subtle)" }}
                    >
                      <span
                        className="text-xs font-mono uppercase"
                        style={{ color: "var(--color-text-muted)", letterSpacing: "0.06em" }}
                      >
                        {label}
                      </span>
                      <span
                        className="text-xs font-mono"
                        style={{
                          color:
                            value === undefined
                              ? "var(--color-text-muted)"
                              : value
                                ? "var(--color-success)"
                                : "var(--color-error)",
                        }}
                      >
                        {value === undefined ? "—" : value ? "pass" : "fail"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Floating accent dot */}
              <div
                className="absolute -top-3 -right-3 w-6 h-6 rounded-full"
                style={{ background: "var(--color-brand)" }}
              />
            </div>
          </div>
        </div>
      </div>

    </section>
  );
}
