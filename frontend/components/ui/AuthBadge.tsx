import { CheckCircle, XCircle } from "@phosphor-icons/react/dist/ssr";

interface AuthBadgeProps {
  label: string;
  valid: boolean | null;
}

export function AuthBadge({ label, valid }: AuthBadgeProps) {
  const color =
    valid === null
      ? "var(--color-text-muted)"
      : valid
        ? "var(--color-success)"
        : "var(--color-error)";

  return (
    <div className="inline-flex items-center gap-1" style={{ color }}>
      {valid === null ? (
        <span
          className="inline-block rounded-full"
          style={{
            width: 16,
            height: 16,
            background: "var(--color-border)",
          }}
          aria-hidden="true"
        />
      ) : valid ? (
        <CheckCircle weight="fill" size={16} aria-hidden="true" />
      ) : (
        <XCircle weight="fill" size={16} aria-hidden="true" />
      )}
      <span
        className="text-xs font-mono uppercase"
        style={{ letterSpacing: "0.05em", color }}
      >
        {label}
      </span>
    </div>
  );
}
