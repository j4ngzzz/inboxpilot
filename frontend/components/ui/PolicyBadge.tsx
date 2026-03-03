type DmarcPolicy = "reject" | "quarantine" | "none" | null;

interface PolicyBadgeProps {
  policy: DmarcPolicy;
}

const POLICY_CONFIG: Record<
  NonNullable<DmarcPolicy>,
  { label: string; bg: string; text: string }
> = {
  reject: {
    label: "reject",
    bg:   "var(--color-success-subtle)",
    text: "var(--color-success)",
  },
  quarantine: {
    label: "quarantine",
    bg:   "var(--color-warning-subtle)",
    text: "var(--color-warning)",
  },
  none: {
    label: "none",
    bg:   "var(--color-error-subtle)",
    text: "var(--color-error)",
  },
};

export function PolicyBadge({ policy }: PolicyBadgeProps) {
  if (!policy) {
    return (
      <span
        className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-mono uppercase"
        style={{
          background: "var(--color-bg-subtle)",
          color: "var(--color-text-muted)",
          letterSpacing: "0.10em",
        }}
      >
        no policy
      </span>
    );
  }

  const cfg = POLICY_CONFIG[policy];
  return (
    <span
      className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-mono uppercase"
      style={{
        background: cfg.bg,
        color: cfg.text,
        letterSpacing: "0.10em",
      }}
    >
      {cfg.label}
    </span>
  );
}
