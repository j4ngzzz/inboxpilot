"use client";

import { ShieldCheck, Envelope, Warning, FileText, Robot, Gauge } from "@phosphor-icons/react";
import type { ReactNode } from "react";

interface Feature {
  icon: ReactNode;
  title: string;
  description: string;
  spanMd: string;  // Tailwind col-span class for md+
}

const FEATURES: Feature[] = [
  {
    icon: <ShieldCheck size={28} weight="fill" />,
    title: "DNS Auth Checks",
    description:
      "Validate SPF, DKIM, and DMARC records with deep analysis. Catch misconfigurations, overly-permissive mechanisms, and missing policies before they affect deliverability.",
    spanMd: "md:col-span-8",
  },
  {
    icon: <Envelope size={28} weight="fill" />,
    title: "Inbox Placement",
    description:
      "Send test emails to seeded Gmail, Outlook, and Yahoo accounts. Know exactly where you land.",
    spanMd: "md:col-span-4",
  },
  {
    icon: <Warning size={28} weight="fill" />,
    title: "Blacklist Monitoring",
    description:
      "Scan 50+ DNSBLs in parallel. Get instant alerts when your IP or domain gets listed.",
    spanMd: "md:col-span-4",
  },
  {
    icon: <FileText size={28} weight="fill" />,
    title: "DMARC Reports",
    description:
      "Upload .xml, .gz, or .zip DMARC aggregate reports. Visualize pass/fail rates across senders.",
    spanMd: "md:col-span-4",
  },
  {
    icon: <Robot size={28} weight="fill" />,
    title: "AI Diagnostics",
    description:
      "Claude analyzes your full deliverability posture and writes prioritized, plain-English fix recommendations.",
    spanMd: "md:col-span-4",
  },
  {
    icon: <Gauge size={28} weight="fill" />,
    title: "Spam Scoring",
    description:
      "Run your email content through SpamAssassin. See exactly which rules trigger and how to fix them.",
    spanMd: "md:col-span-8",
  },
];

export function FeaturesSection() {
  return (
    <section className="cv-auto py-24" style={{ background: "var(--color-bg-subtle)" }}>
      <div className="page-container">
        <div className="mb-12">
          <h2
            style={{
              fontSize: "var(--text-3xl)",
              fontWeight: 700,
              letterSpacing: "-0.02em",
              color: "var(--color-text-primary)",
            }}
          >
            Everything your email needs.
          </h2>
          <p
            className="mt-2 text-lg"
            style={{ color: "var(--color-text-secondary)", maxWidth: "50ch" }}
          >
            A complete diagnostic suite — not just a DNS record checker.
          </p>
        </div>

        {/* Bento grid — 12-column, asymmetric tile sizes */}
        <div className="grid grid-cols-12 gap-4">
          {FEATURES.map((feature) => (
            <div
              key={feature.title}
              className={`reveal rounded-2xl p-6 flex flex-col gap-3 col-span-12 ${feature.spanMd}`}
              style={{
                background: "var(--color-surface)",
                border: "1px solid var(--color-border)",
                transition: "transform 200ms ease-out",
              }}
              onMouseEnter={(e) => {
                if (window.matchMedia("(prefers-reduced-motion: no-preference)").matches) {
                  (e.currentTarget as HTMLElement).style.transform = "scale(1.02)";
                }
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLElement).style.transform = "scale(1)";
              }}
            >
              <div style={{ color: "var(--color-brand)" }}>{feature.icon}</div>
              <h3
                className="text-base font-semibold"
                style={{ color: "var(--color-text-primary)", letterSpacing: "-0.01em" }}
              >
                {feature.title}
              </h3>
              <p
                className="text-sm"
                style={{ color: "var(--color-text-secondary)", lineHeight: 1.6 }}
              >
                {feature.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
