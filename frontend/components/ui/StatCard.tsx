interface StatCardProps {
  label: string;
  value: string | number | null;
  unit?: string;
  trend?: "up" | "down" | "neutral";
  trendValue?: string;
  colorOverride?: string;
}

export function StatCard({
  label,
  value,
  unit,
  trend,
  trendValue,
  colorOverride,
}: StatCardProps) {
  const trendColor =
    trend === "up"
      ? "var(--color-success)"
      : trend === "down"
        ? "var(--color-error)"
        : "var(--color-text-muted)";

  return (
    <div
      className="rounded-card p-4"
      style={{
        background: "var(--color-surface)",
        border: "var(--card-border)",
        boxShadow: "var(--card-shadow)",
      }}
    >
      <p
        className="text-xs uppercase font-medium mb-2"
        style={{ color: "var(--color-text-muted)", letterSpacing: "0.10em" }}
      >
        {label}
      </p>
      <div className="flex items-end gap-1">
        <span
          className="stat-value text-2xl font-semibold leading-none"
          style={{
            color: colorOverride ?? "var(--color-text-primary)",
            fontFamily: "var(--font-geist-mono, 'Geist Mono', monospace)",
          }}
        >
          {value !== null && value !== undefined ? value : "--"}
        </span>
        {unit && (
          <span
            className="text-sm pb-0.5"
            style={{ color: "var(--color-text-muted)" }}
          >
            {unit}
          </span>
        )}
      </div>
      {trend && trendValue && (
        <p className="text-xs mt-1" style={{ color: trendColor }}>
          {trend === "up" ? "↑" : trend === "down" ? "↓" : "→"} {trendValue}
        </p>
      )}
    </div>
  );
}
