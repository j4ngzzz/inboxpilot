interface SkeletonLineProps {
  width?: string;
  height?: string;
}

export function SkeletonLine({
  width = "100%",
  height = "1rem",
}: SkeletonLineProps) {
  return (
    <span
      className="skeleton block"
      style={{ width, height }}
      aria-hidden="true"
    />
  );
}

interface SkeletonCircleProps {
  size?: number;
}

export function SkeletonCircle({ size = 40 }: SkeletonCircleProps) {
  return (
    <span
      className="skeleton block"
      style={{ width: size, height: size, borderRadius: "50%" }}
      aria-hidden="true"
    />
  );
}

interface SkeletonCardProps {
  lines?: number;
  showHeader?: boolean;
}

export function SkeletonCard({ lines = 3, showHeader = true }: SkeletonCardProps) {
  return (
    <div
      className="rounded-card p-4"
      style={{
        background: "var(--color-surface)",
        border: "var(--card-border)",
      }}
      aria-hidden="true"
    >
      {showHeader && (
        <div className="mb-3">
          <SkeletonLine width="60%" height="1.1rem" />
        </div>
      )}
      <div className="space-y-2">
        {Array.from({ length: lines }).map((_, i) => (
          <SkeletonLine
            key={i}
            width={`${100 - i * 15}%`}
            height="0.875rem"
          />
        ))}
      </div>
    </div>
  );
}
