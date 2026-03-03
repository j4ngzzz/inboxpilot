import { Check } from "@phosphor-icons/react/dist/ssr";

interface PricingTier {
  name: string;
  price: string;
  period: string;
  description: string;
  features: string[];
  highlight?: boolean;
  cta: string;
}

const TIERS: PricingTier[] = [
  {
    name: "Starter",
    price: "Free",
    period: "",
    description: "For developers who want to understand their email setup.",
    cta: "Get started",
    features: [
      "5 domain checks per day",
      "SPF, DKIM, DMARC validation",
      "MX record analysis",
      "Basic blacklist scan (10 lists)",
    ],
  },
  {
    name: "Pro",
    price: "$29",
    period: "/ month",
    description: "For growing companies with email deliverability requirements.",
    highlight: true,
    cta: "Start free trial",
    features: [
      "Unlimited domain checks",
      "Full blacklist scan (50+ lists)",
      "Inbox placement testing",
      "DMARC report upload & analysis",
      "AI-powered fix recommendations",
      "Spam score analysis",
      "Historical tracking & alerts",
    ],
  },
  {
    name: "Enterprise",
    price: "Custom",
    period: "",
    description: "For agencies and high-volume senders managing multiple domains.",
    cta: "Contact us",
    features: [
      "Everything in Pro",
      "Unlimited domains",
      "API access",
      "Webhook alerts",
      "Dedicated support",
      "SLA guarantee",
    ],
  },
];

export function PricingSection() {
  return (
    <section className="cv-auto py-24" style={{ background: "var(--color-bg)" }}>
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
            Simple pricing.
          </h2>
          <p
            className="mt-2 text-lg"
            style={{ color: "var(--color-text-secondary)", maxWidth: "40ch" }}
          >
            Start free. Scale when you need it.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {TIERS.map((tier) => (
            <div
              key={tier.name}
              className="rounded-2xl p-6 flex flex-col gap-4"
              style={{
                background: tier.highlight
                  ? "var(--color-brand)"
                  : "var(--color-surface)",
                border: tier.highlight
                  ? "none"
                  : "1px solid var(--color-border)",
                color: tier.highlight
                  ? "var(--primitive-neutral-0)"
                  : "inherit",
              }}
            >
              <div>
                <p
                  className="text-xs font-mono uppercase"
                  style={{
                    letterSpacing: "0.08em",
                    color: tier.highlight
                      ? "rgba(255,255,255,0.7)"
                      : "var(--color-text-muted)",
                  }}
                >
                  {tier.name}
                </p>
                <div className="flex items-baseline gap-1 mt-2">
                  <span
                    className="stat-value text-3xl font-bold"
                    style={{
                      color: tier.highlight
                        ? "var(--primitive-neutral-0)"
                        : "var(--color-text-primary)",
                    }}
                  >
                    {tier.price}
                  </span>
                  <span
                    className="text-sm"
                    style={{
                      color: tier.highlight
                        ? "rgba(255,255,255,0.7)"
                        : "var(--color-text-muted)",
                    }}
                  >
                    {tier.period}
                  </span>
                </div>
                <p
                  className="text-sm mt-2"
                  style={{
                    color: tier.highlight
                      ? "rgba(255,255,255,0.85)"
                      : "var(--color-text-secondary)",
                    maxWidth: "32ch",
                  }}
                >
                  {tier.description}
                </p>
              </div>

              <ul className="space-y-2 flex-1">
                {tier.features.map((f) => (
                  <li key={f} className="flex items-start gap-2 text-sm">
                    <Check
                      size={14}
                      weight="bold"
                      className="flex-shrink-0 mt-0.5"
                      style={{
                        color: tier.highlight
                          ? "rgba(255,255,255,0.9)"
                          : "var(--color-success)",
                      }}
                      aria-hidden="true"
                    />
                    <span
                      style={{
                        color: tier.highlight
                          ? "rgba(255,255,255,0.85)"
                          : "var(--color-text-secondary)",
                        maxWidth: "100%",
                      }}
                    >
                      {f}
                    </span>
                  </li>
                ))}
              </ul>

              <button
                className="btn-interactive mt-2 w-full py-2.5 rounded text-sm font-semibold"
                style={{
                  background: tier.highlight
                    ? "rgba(255,255,255,0.15)"
                    : "var(--btn-primary-bg)",
                  color: tier.highlight
                    ? "var(--primitive-neutral-0)"
                    : "var(--btn-primary-text)",
                  border: tier.highlight ? "1px solid rgba(255,255,255,0.3)" : "none",
                  boxShadow: tier.highlight ? "none" : "var(--btn-shadow)",
                }}
              >
                {tier.cta}
              </button>
            </div>
          ))}
        </div>
      </div>

    </section>
  );
}
