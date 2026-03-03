# Dark Mode System

---

## Core Principle: Elevation via Light, Not Shadow

In dark mode, shadows are near-invisible against dark backgrounds. The solution
(from Material Design 3) is tonal surface elevation — surfaces get progressively
lighter to convey depth. A card is slightly lighter than the page. A modal is
lighter still. No shadows needed for hierarchy.

---

## Full Token Override

Swap semantic tokens only at `[data-theme="dark"]`.
Component styles never change — only the values the tokens point to.

```css
[data-theme="dark"] {
  /* ── Backgrounds: progressively lighter = higher elevation ── */
  --color-bg:              oklch(0.12 0.01 var(--primitive-hue-neutral));  /* base canvas */
  --color-bg-subtle:       oklch(0.15 0.01 var(--primitive-hue-neutral));  /* subtle zones */
  --color-surface:         oklch(0.17 0.01 var(--primitive-hue-neutral));  /* cards L1 */
  --color-surface-raised:  oklch(0.20 0.01 var(--primitive-hue-neutral));  /* raised cards L2 */
  --color-surface-overlay: oklch(0.24 0.01 var(--primitive-hue-neutral));  /* modals/popovers L3 */

  /* ── Text: off-white, NOT #ffffff ── */
  --color-text-primary:    oklch(0.93 0.01 var(--primitive-hue-neutral));
  --color-text-secondary:  oklch(0.72 0.01 var(--primitive-hue-neutral));
  --color-text-muted:      oklch(0.55 0.01 var(--primitive-hue-neutral));

  /* ── Borders: replace shadows on dark ── */
  --color-border:          oklch(0.30 0.01 var(--primitive-hue-neutral));
  --color-border-subtle:   oklch(0.22 0.01 var(--primitive-hue-neutral));

  /* ── Brand accent: desaturate 25% for dark surfaces ── */
  /* Vibrant hues "vibrate" on dark — reduced chroma prevents visual fatigue */
  --color-brand:           oklch(from var(--primitive-accent-500) calc(l + 0.05) calc(c * 0.75) h);
  --color-brand-hover:     oklch(from var(--primitive-accent-500) calc(l + 0.12) calc(c * 0.8)  h);
  --color-brand-subtle:    oklch(from var(--primitive-accent-500) 0.20 calc(c * 0.4) h);

  /* ── Semantic status colors: lighter on dark for contrast ── */
  --color-error:           oklch(0.65 0.20 25);
  --color-error-subtle:    oklch(0.18 0.08 25);
  --color-success:         oklch(0.65 0.15 145);
  --color-warning:         oklch(0.75 0.15 75);
}
```

> **Note:** The relative color syntax `oklch(from ... l c h)` requires
> `@supports (color: oklch(from red l c h))`. Wrap in `@supports` for
> production. Static fallback values outside the block.

---

## light-dark() Function [for simple single-value switches]

```css
:root { color-scheme: light dark; }

/* Replaces media query duplication for simple properties */
.element {
  background: light-dark(var(--primitive-neutral-50), oklch(0.17 0.01 85));
  color:      light-dark(var(--primitive-neutral-900), oklch(0.93 0.01 85));
  border-color: light-dark(oklch(0.88 0.01 85), oklch(0.30 0.01 85));
}
```

---

## Dark Mode Card Depth [1px borders replace box-shadows]

```css
[data-theme="dark"] .card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-subtle);
  box-shadow:
    0 0 0 0.5px oklch(1 0 0 / 0.04),    /* subtle top edge catch-light */
    0 4px 24px oklch(0 0 0 / 0.35);     /* deep shadow — works on dark backgrounds */
}

/* Elevated surface (drawer, modal) */
[data-theme="dark"] .surface-elevated {
  background: var(--color-surface-raised);
  border: 1px solid var(--color-border);
  box-shadow: 0 8px 48px oklch(0 0 0 / 0.5);
}

/* Premium floating element glow */
[data-theme="dark"] .floating-element {
  box-shadow:
    0 0 0 1px var(--color-border),
    0 0 24px oklch(from var(--color-brand) l c h / 0.12);  /* soft brand glow */
}
```

---

## Toggle Implementation [React]

```jsx
'use client';
import { useState, useEffect } from 'react';

export function ThemeToggle() {
  const [theme, setTheme] = useState('light');

  useEffect(() => {
    // Respect system preference on first load
    const systemPreference = window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark' : 'light';
    const stored = localStorage.getItem('theme') ?? systemPreference;
    setTheme(stored);
    document.documentElement.setAttribute('data-theme', stored);
  }, []);

  function toggleTheme() {
    const next = theme === 'light' ? 'dark' : 'light';
    setTheme(next);
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('theme', next);
  }

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
      aria-pressed={theme === 'dark'}
    >
      {/* Icon here — SunIcon / MoonIcon */}
    </button>
  );
}
```

---

## Dark Mode Anti-patterns

```
❌ Never invert colors — dark mode is not color: invert(1)
❌ Never use pure #000000 background — use near-black oklch(0.10–0.14 ...)
❌ Never use pure #ffffff text — use off-white oklch(0.92–0.95 ...)
❌ Never use the same accent chroma as light mode — desaturate 20–30%
❌ Never assume box-shadow works for depth — use tonal elevation instead
❌ Never use Tailwind's dark: prefix without token architecture —
   it leads to color sprawl across hundreds of class overrides
```

---

## Dark Mode Glassmorphism

```css
[data-theme="dark"] .glass {
  background: oklch(1 0 0 / 0.06);           /* lighter, less opaque */
  backdrop-filter: blur(32px) saturate(150%); /* stronger blur needed */
  border: 1px solid oklch(1 0 0 / 0.08);
  box-shadow:
    inset 0 1px 0 oklch(1 0 0 / 0.10),
    0 4px 32px oklch(0 0 0 / 0.4);
}
```
