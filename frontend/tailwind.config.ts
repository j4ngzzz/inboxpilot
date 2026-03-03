import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./hooks/**/*.{js,ts,jsx,tsx}",
    "./lib/**/*.{js,ts,jsx,tsx}",
  ],
  // Dark mode is purely token-driven via [data-theme="dark"] — no dark: prefix used
  darkMode: ["class", '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        bg:              "var(--color-bg)",
        "bg-subtle":     "var(--color-bg-subtle)",
        surface:         "var(--color-surface)",
        "surface-raised":"var(--color-surface-raised)",
        text:            "var(--color-text-primary)",
        "text-secondary":"var(--color-text-secondary)",
        "text-muted":    "var(--color-text-muted)",
        border:          "var(--color-border)",
        "border-subtle": "var(--color-border-subtle)",
        brand:           "var(--color-brand)",
        "brand-hover":   "var(--color-brand-hover)",
        "brand-subtle":  "var(--color-brand-subtle)",
        error:           "var(--color-error)",
        "error-subtle":  "var(--color-error-subtle)",
        success:         "var(--color-success)",
        "success-subtle":"var(--color-success-subtle)",
        warning:         "var(--color-warning)",
        "warning-subtle":"var(--color-warning-subtle)",
      },
      fontFamily: {
        sans: ["var(--font-geist-sans)", "Geist", "system-ui", "sans-serif"],
        mono: ["var(--font-geist-mono)", "Geist Mono", "ui-monospace", "monospace"],
      },
      fontSize: {
        xs:   "var(--text-xs)",
        sm:   "var(--text-sm)",
        base: "var(--text-base)",
        lg:   "var(--text-lg)",
        xl:   "var(--text-xl)",
        "2xl":"var(--text-2xl)",
        "3xl":"var(--text-3xl)",
        "4xl":"var(--text-4xl)",
        hero: "var(--text-hero)",
      },
      borderRadius: {
        DEFAULT: "var(--btn-radius)",
        card: "var(--card-radius)",
      },
      transitionDuration: {
        enter: "var(--primitive-duration-fast)",
        exit:  "var(--primitive-duration-base)",
        slow:  "var(--primitive-duration-slow)",
      },
      transitionTimingFunction: {
        luxury:   "var(--primitive-ease-luxury)",
        standard: "var(--primitive-ease-standard)",
        snap:     "var(--primitive-ease-snap)",
      },
      spacing: {
        "1": "var(--primitive-space-1)",
        "2": "var(--primitive-space-2)",
        "4": "var(--primitive-space-4)",
        "6": "var(--primitive-space-6)",
        "8": "var(--primitive-space-8)",
        "12":"var(--primitive-space-12)",
        "16":"var(--primitive-space-16)",
        "24":"var(--primitive-space-24)",
      },
      maxWidth: {
        prose: "65ch",
        layout: "1400px",
      },
      animation: {
        shimmer: "shimmer 1.8s ease-in-out infinite",
      },
      keyframes: {
        shimmer: {
          from: { backgroundPosition: "-200% center" },
          to:   { backgroundPosition:  "200% center" },
        },
      },
    },
  },
  plugins: [],
};

export default config;
