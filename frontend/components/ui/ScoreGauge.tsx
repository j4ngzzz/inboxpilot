"use client";

import { getScoreColor } from "@/lib/constants";

interface ScoreGaugeProps {
  score: number | null;
  size?: "sm" | "md" | "lg";
  label?: string;
}

const SIZES = {
  sm: { diameter: 64,  stroke: 6,  textSize: "text-sm"  },
  md: { diameter: 96,  stroke: 8,  textSize: "text-xl"  },
  lg: { diameter: 128, stroke: 10, textSize: "text-2xl" },
};

const COLOR_MAP = {
  success: "var(--color-success)",
  warning: "var(--color-warning)",
  error:   "var(--color-error)",
  unknown: "var(--color-border)",
};

export function ScoreGauge({ score, size = "md", label }: ScoreGaugeProps) {
  const { diameter, stroke, textSize } = SIZES[size];
  const radius = (diameter - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const color = getScoreColor(score);
  const strokeColor = COLOR_MAP[color];

  // Arc from 225° to 315° (270° sweep)
  const arcStart = 225;
  const arcSweep = 270;
  const pct = score !== null ? Math.max(0, Math.min(100, score)) / 100 : 0;
  const offset = circumference - pct * (arcSweep / 360) * circumference;

  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const cx = diameter / 2;
  const cy = diameter / 2;

  const startX = cx + radius * Math.cos(toRad(arcStart));
  const startY = cy + radius * Math.sin(toRad(arcStart));
  const endDeg = arcStart + arcSweep;
  const endX = cx + radius * Math.cos(toRad(endDeg));
  const endY = cy + radius * Math.sin(toRad(endDeg));

  const trackPath = `M ${startX} ${startY} A ${radius} ${radius} 0 1 1 ${endX} ${endY}`;

  return (
    <div
      className="inline-flex flex-col items-center gap-1"
      role="img"
      aria-label={`Score: ${score !== null ? score : "unknown"}`}
    >
      <div className="relative" style={{ width: diameter, height: diameter }}>
        <svg
          width={diameter}
          height={diameter}
          viewBox={`0 0 ${diameter} ${diameter}`}
          fill="none"
        >
          {/* Track */}
          <path
            d={trackPath}
            stroke="var(--color-border)"
            strokeWidth={stroke}
            strokeLinecap="round"
            fill="none"
          />
          {/* Value arc */}
          <path
            d={trackPath}
            stroke={strokeColor}
            strokeWidth={stroke}
            strokeLinecap="round"
            fill="none"
            strokeDasharray={`${(arcSweep / 360) * circumference} ${circumference}`}
            strokeDashoffset={offset}
            style={{
              transition: "stroke-dashoffset 0.6s cubic-bezier(0.16, 1, 0.3, 1)",
            }}
          />
        </svg>
        {/* Center text */}
        <div
          className={`absolute inset-0 flex items-center justify-center score-value font-mono font-semibold ${textSize}`}
          style={{ color: strokeColor }}
        >
          {score !== null ? score : "--"}
        </div>
      </div>
      {label && (
        <span
          className="text-xs uppercase tracking-wider"
          style={{ color: "var(--color-text-muted)", letterSpacing: "0.10em" }}
        >
          {label}
        </span>
      )}
    </div>
  );
}
