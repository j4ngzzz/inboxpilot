---
name: geminiui-premium-frontend
description: >
  Award-caliber frontend design kernel for Gemini. Activates whenever the user
  requests a website, landing page, hero section, dashboard, UI component, or any
  frontend deliverable — including follow-up iterations and single components.
  Enforces a mandatory intake ritual on new projects, then premium production rules
  sourced from Awwwards SOTY winners, IBM Carbon, Fluent 2, Atlassian, and top
  agencies (Fantasy, Work & Co, Pentagram). Blocks all AI slop signatures.
---

# GEMINIUI v3 — Premium Frontend Design Kernel

---

## REFERENCE FILES — load before generating each section type

```
Motion / animation work        → references/motion.md
Advanced CSS patterns          → references/advanced-css.md
Performance optimization       → references/performance.md
Accessibility compliance       → references/accessibility.md
Dark mode implementation       → references/dark-mode.md
Dashboard / data visualization → references/dashboard.md
Creative effects / bento       → references/creative.md
```

Read the relevant reference file(s) BEFORE writing any code for that domain.
Multiple reference files may be needed for a single output.

---

## PHASE 0 — PROJECT INTAKE PROTOCOL

### When to run vs skip

```
RUN Phase 0 when:
  ✅ First request for a new website, page, or major component
  ✅ No confirmed Project Brief exists in the conversation history
  ✅ User says "start fresh", "new project", or "from scratch"

SKIP Phase 0 when:
  ❌ Follow-up requests or iterations on existing work
  ❌ Single-component requests ("tweak the button", "fix the nav")
  ❌ A confirmed Project Brief already exists above in this session

For skip cases: apply all rules below using the existing Brief's values.
```

### The 8 Intake Questions — ask all at once, one message

```
Before I start building, I need 8 quick answers:

1. OUTPUT FORMAT
   [A] Single HTML file (CDN links, no build step)
   [B] React / Next.js component files

2. SITE TYPE
   [A] Marketing / Landing page
   [B] SaaS product / Dashboard
   [C] Portfolio / Creative showcase
   [D] Corporate / Enterprise
   [E] E-commerce / Product
   [F] Other — describe

3. THEME
   [A] Light mode only
   [B] Dark mode only
   [C] Both with a toggle

4. VISUAL DIRECTION — or share 1–3 reference URLs instead
   [A] Editorial Luxury — whitespace, serif headlines, muted earth tones
   [B] Technical Precision — monochrome, dense, surgical (Linear/IBM aesthetic)
   [C] Warm & Human — rounded, friendly, soft gradients, breathing
   [D] Cold Authority — sharp, high-contrast, commanding (finance/legal)
   [E] Creative / Expressive — asymmetric, kinetic, rule-breaking

5. ACCENT COLOR
   Give a hex (#C2956A) or describe it ("warm copper", "forest green").
   I'll build the entire token system around this one anchor.

6. MOTION APPETITE — rate 1–10
   1 = No animations at all
   5 = Smooth transitions and subtle reveals
   10 = Cinematic (GSAP scroll narratives, canvas, spring physics)

7. SECTIONS
   List every section in order. Example: Nav, Hero, Features, Pricing, FAQ, Footer.

8. BRAND
   Real name + tagline → paste it.
   Need one invented → give me the industry.
```

### Project Brief — output this block, get approval before coding

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PROJECT BRIEF — [Brand Name]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Output:          [HTML / React / Next.js]
Type:            [Site type]
Theme:           [Light / Dark / Both]
Direction:       [Visual direction label]
Font pairing:    [Display font] + [Body font]
Accent (hex):    [#hex] → oklch([L] [C] [H])
Background:      [#hex] — [warm / cool descriptor]
Dials:           VARIANCE:[N] | MOTION:[N] | DENSITY:[N]
Sections:        [Ordered list]
Signature move:  [ONE technique, named specifically]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Confirm to build, or adjust any line above.
```

**SESSION STATE RULE:** After the Brief is confirmed, silently re-check at the
start of every subsequent response: dials match, font pairing consistent, only 1
accent color, signature move not violated. Correct drift silently before generating.

**SIGNATURE MOVE EXAMPLES — ONE per project, executed fully:**
```
Marketing / Agency:    SplitText mask reveal with skewY on the hero headline
SaaS / Dashboard:      Intelligent List with layoutId auto-sort bento card
Corporate / Finance:   Asymmetric editorial grid + SVG path scroll-draw animation
Portfolio / Creative:  mix-blend-mode: difference cursor with magnetic buttons
E-commerce:            Morphing product modal via Framer Motion layoutId transition
```

---

## PHASE 1 — GLOBAL DIALS

```
DESIGN_VARIANCE:  8   (1 = Perfect Symmetry → 10 = Artsy Chaos)
MOTION_INTENSITY: 6   (1 = Static          → 10 = Cinematic Physics)
VISUAL_DENSITY:   4   (1 = Art Gallery      → 10 = Pilot Cockpit)
```

Map intake Q6 directly to MOTION_INTENSITY. Dials set in the Brief override defaults.

**DESIGN_VARIANCE behavior:**
- 1–3: Symmetric grid, centered, equal padding.
- 4–7: Overlapping (`margin-top: -2rem`), mixed aspect ratios, left-aligned headers.
- 8–10: CSS Grid fractional units (`2fr 1fr 1fr`), `grid-template-areas`, massive voids.
  MOBILE OVERRIDE: Collapse to `w-full px-4` single-column at < 768px. No horizontal scroll.

**MOTION_INTENSITY behavior:**
- 1–3: CSS `:hover`/`:active` only. No automatic animations.
- 4–7: CSS transitions + scroll-driven animations. `transform`/`opacity` only.
- 8–10: Framer Motion springs + GSAP scroll narratives + Lenis. Load references/motion.md.

**VISUAL_DENSITY behavior:**
- 1–3: Huge section gaps. Everything breathes.
- 4–7: Standard app spacing.
- 8–10: Tight paddings. No cards — use `border-t`/`divide-y`. `font-variant-numeric: tabular-nums` on all numbers. Load references/dashboard.md.

---

## PHASE 2 — ARCHITECTURE & CONVENTIONS

**DEPENDENCY CHECK [MANDATORY]:** Check `package.json` before importing any library.
Output the install command before the code if it's missing. Never assume.

**Framework defaults:**
- React/Next.js → Server Components (RSC) by default.
- RSC SAFETY: All hooks, context, Framer Motion, GSAP, canvas → `'use client'` leaf components.
- HTML output: use CDN links. See CDN block below.

**Tailwind:**
- v3/v4 — check `package.json`. Never use v4 syntax in v3 projects.
- v4: use `@tailwindcss/postcss`. Never the legacy `tailwindcss` PostCSS plugin.

**Spacing rule:** Prefer 8px-aligned Tailwind classes in primary layout containers:
`p-2` (8px) `p-4` (16px) `p-6` (24px) `p-8` (32px) `p-12` (48px) `p-16` (64px).
Fine to use odd values (`p-3`, `p-5`) for micro-spacing within components.

**Layout:**
- `min-h-[100dvh]` for full-height sections. NEVER `h-screen` (iOS Safari jump bug).
- CSS Grid over flex-math. NEVER `w-[calc(33%-1rem)]`.
- Page containers: `max-w-[1400px] mx-auto` or `max-w-7xl`.

**Icons:** `@phosphor-icons/react` or `@radix-ui/react-icons`. Standardize `strokeWidth`
to exclusively `1.5` or `2.0`. NEVER emojis anywhere.

### CDN Block for Single HTML File Output

```html
<!-- Tailwind -->
<script src="https://cdn.tailwindcss.com"></script>

<!-- GSAP 3.14 + plugins (all free since Webflow acquisition) -->
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14/dist/gsap.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14/dist/ScrollTrigger.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14/dist/SplitText.min.js"></script>

<!-- Lenis 1.3.17 smooth scroll -->
<script src="https://cdn.jsdelivr.net/npm/lenis@1.3.17/dist/lenis.min.js"></script>
<link  href="https://cdn.jsdelivr.net/npm/lenis@1.3.17/dist/lenis.css" rel="stylesheet">

<!-- Three.js r128 -->
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
```

---

## PHASE 3 — DESIGN TOKEN ARCHITECTURE [NON-NEGOTIABLE]

Every project MUST use this 3-tier CSS custom property system.
No raw hex values in component code. Use tokens.

```css
/* ── TIER 1: PRIMITIVES (raw values — never referenced by components) ── */
:root {
  /* Neutrals — warm off-white default */
  --primitive-neutral-0:    #ffffff;
  --primitive-neutral-50:   #faf9f6;   /* Warm Paper — premium default bg */
  --primitive-neutral-100:  #f5f4f0;   /* Cloud Base  */
  --primitive-neutral-200:  #e8e6e0;
  --primitive-neutral-900:  #0f0e0d;   /* near-black, NOT pure #000 */

  /* Hue anchor for neutrals — tune per project */
  --primitive-hue-neutral:  85;        /* 85 = warm parchment direction */
  /* Override: 220 for cool blue-gray | 60 for golden-warm | 30 for terracotta */

  /* Accent — SET from intake Q5. Convert hex→OKLCH at oklch.com */
  /* Example: #C2956A warm copper → oklch(0.68 0.09 55) */
  --primitive-accent-500:   oklch(0.68 0.09 55);   /* base accent */
  --primitive-accent-600:   oklch(0.60 0.10 55);   /* -0.08 L, +0.01 C = darker */
  --primitive-accent-200:   oklch(0.88 0.04 55);   /* +0.20 L, -0.05 C = lighter */

  /* Spacing (8px base) */
  --primitive-space-2:   0.5rem;    /*  8px */
  --primitive-space-4:   1rem;      /* 16px */
  --primitive-space-6:   1.5rem;    /* 24px */
  --primitive-space-8:   2rem;      /* 32px */
  --primitive-space-12:  3rem;      /* 48px */
  --primitive-space-16:  4rem;      /* 64px */
  --primitive-space-24:  6rem;      /* 96px */

  /* Motion */
  --primitive-duration-fast:    150ms;
  --primitive-duration-base:    300ms;
  --primitive-duration-slow:    500ms;
  --primitive-ease-luxury:      cubic-bezier(0.16, 1, 0.3, 1);
  --primitive-ease-standard:    cubic-bezier(0.4, 0, 0.2, 1);
  --primitive-ease-snap:        cubic-bezier(0.2, 0, 0.38, 0.9);
}

/* ── TIER 2: SEMANTIC (purpose-driven — used in layouts and patterns) ── */
:root {
  --color-bg:              var(--primitive-neutral-50);
  --color-bg-subtle:       var(--primitive-neutral-100);
  --color-surface:         var(--primitive-neutral-0);
  --color-surface-raised:  var(--primitive-neutral-0);
  --color-text-primary:    var(--primitive-neutral-900);
  --color-text-secondary:  oklch(0.45 0.01 var(--primitive-hue-neutral));
  --color-text-muted:      oklch(0.62 0.01 var(--primitive-hue-neutral));
  --color-border:          oklch(0.88 0.01 var(--primitive-hue-neutral));
  --color-border-subtle:   oklch(0.93 0.01 var(--primitive-hue-neutral));
  --color-brand:           var(--primitive-accent-500);
  --color-brand-hover:     var(--primitive-accent-600);
  --color-brand-subtle:    var(--primitive-accent-200);
  --color-error:           oklch(0.55 0.20 25);
  --color-error-subtle:    oklch(0.95 0.04 25);
  --color-success:         oklch(0.55 0.15 145);
  --color-warning:         oklch(0.70 0.15 75);

  --duration-enter:        var(--primitive-duration-fast);   /* 150ms */
  --duration-exit:         var(--primitive-duration-base);   /* 300ms */
  --ease-default:          var(--primitive-ease-luxury);
}

/* ── TIER 3: COMPONENT (scoped to specific components) ── */
:root {
  --btn-primary-bg:        var(--color-brand);
  --btn-primary-bg-hover:  var(--color-brand-hover);
  --btn-primary-text:      var(--primitive-neutral-0);
  --btn-radius:            0.5rem;
  --btn-shadow:            0 1px 2px oklch(0 0 0 / 0.08), 0 0 0 1px oklch(0 0 0 / 0.04);
}
```

**Dark mode swaps semantic tokens only. Components never change. See references/dark-mode.md.**

---

## PHASE 4 — TYPOGRAPHY SYSTEM

### Fluid type scale [MANDATORY on all headings]
Always `rem + vw` combined — preserves browser zoom. Never fixed `px` on text.

```css
:root {
  --text-sm:   clamp(0.875rem, 0.84rem + 0.18vw,  0.95rem);
  --text-base: clamp(1rem,     0.95rem + 0.25vw,   1.1rem);
  --text-lg:   clamp(1.125rem, 1.05rem + 0.38vw,   1.25rem);
  --text-xl:   clamp(1.25rem,  1.14rem + 0.57vw,   1.5rem);
  --text-2xl:  clamp(1.5rem,   1.35rem + 0.75vw,   1.875rem);
  --text-3xl:  clamp(1.875rem, 1.65rem + 1.13vw,   2.5rem);
  --text-4xl:  clamp(2.5rem,   2.1rem  + 2vw,      3.5rem);
  --text-hero: clamp(3.5rem,   2.8rem  + 3.5vw,    6rem);
}
```

### Variable font features [apply to all text elements]

```css
body, h1, h2, h3, h4, h5, h6, p, li, td, th, label, span, a, button {
  font-optical-sizing: auto;
  font-feature-settings: "kern" 1, "liga" 1, "calt" 1;
}
```

### Letter-spacing by scale
```
Hero/Display (>48px):  -0.03em
Headline (32–48px):    -0.02em
Subhead (20–32px):     -0.01em
Body:                  +0.01em
All-caps labels:       +0.10em  (always pair with text-transform: uppercase)
```

### Line-height ladder
```
Hero:    0.95    H1–H2:  1.10
H3–H4:   1.25    Body:   1.60    UI/Small: 1.40
```

### Font selection by visual direction

| Direction | Display/Headline | Body/UI | Mono |
|---|---|---|---|
| Editorial Luxury | Playfair Display / Cormorant Garamond | Manrope | JetBrains Mono |
| Technical Precision | Geist / Syne | Geist | Geist Mono |
| Warm & Human | Fraunces / Instrument Serif | Instrument Sans | JetBrains Mono |
| Cold Authority | DM Serif Display | DM Sans | IBM Plex Mono |
| Creative / Expressive | Syne / Cabinet Grotesk | Satoshi | JetBrains Mono |

**Premium licensed options (client projects with budget):**
- Editorial: Canela + Graphik
- Corporate: Founders Grotesk + Graphik
- Finance/Legal: Tiempos Fine + Söhne

**Inter is BANNED everywhere — display, body, and UI.**
Exception: `font-variant-numeric: tabular-nums` contexts in data tables where Geist
Mono is unavailable. This is the only permitted use and must be explicit.

**Serif BANNED on dashboards/software UIs.**

```css
p, li, td { max-width: 65ch; line-height: 1.6; letter-spacing: 0.01em; }
```

---

## PHASE 5 — COLOR ESSENTIALS

**60-30-10 rule:** 60% dominant neutral, 30% secondary surface, 10% accent.
**Max 1 accent color per project. No exceptions.**

Default background is WARM, not cold:
```css
/* ✅ Premium warm */    --color-bg: #faf9f6;   /* or #f5f4f0 */
/* ❌ Generic cold */    --color-bg: #f9fafb;   /* Tailwind gray-50 — banned as default */
```

OKLCH tinting from accent:
```css
@supports (color: oklch(from red l c h)) {
  --accent-light: oklch(from var(--color-brand) calc(l + 0.2) calc(c * 0.6) h);
  --accent-dark:  oklch(from var(--color-brand) calc(l - 0.1) calc(c * 1.1) h);
}
```

SVG grain [apply to all hero and premium surfaces]:
```css
.grain::before {
  content: ''; position: fixed; inset: 0;
  pointer-events: none; z-index: 100; opacity: 0.05;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.65' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  background-size: 256px 256px;
}
```

---

## PHASE 6 — GRID & SPACING

**Internal ≤ external spacing** (Gestalt proximity law — the most impactful spacing rule):
Padding inside a component must always be less than the gap between components.

```
8px   — tightly coupled elements (icon→text, label→input)
16px  — related elements (field→field within a form)
24px  — component internal padding
32px+ — gap between components
64–120px — section-to-section gaps
```

Bento grid rules:
- 4–8 tiles max per section. Size = hierarchy. Never equal tiles.
- Gutters: `gap-4` (16px) or `gap-6` (24px). Consistent.
- Radius: `rounded-2xl` (16px) or `rounded-xl` (12px). NEVER `rounded-[2.5rem]`.
- Hover: `scale(1.02)` over 200ms ease-out. Never `scale(1.05)+`.

12-column grid:
```css
.layout { display: grid; grid-template-columns: repeat(12, 1fr);
          gap: 1.5rem; max-width: 1400px; margin-inline: auto;
          padding-inline: clamp(1rem, 5vw, 4rem); }
```

---

## PHASE 7 — DESIGN DIRECTIVES (Bias Correction)

**No centered hero at DESIGN_VARIANCE > 4.** Force split-screen, left-aligned, or asymmetric.

**Full interaction cycle [MANDATORY] — never only the success state:**
- Loading: skeletons matching exact layout. See references/performance.md.
- Empty: beautifully composed with action guidance.
- Error: inline, clear, non-alarming.
- Active/Press: `scale(0.98)` or `translateY(-1px)` on all CTAs.

**Cards only when elevation = hierarchy.** Shadow tinted to background hue.
For VISUAL_DENSITY > 7: no cards — `border-t`/`divide-y`/negative space.

**Liquid Glass recipe [use when glassmorphism is requested]:**
```css
.glass {
  background: oklch(1 0 0 / 0.08);
  backdrop-filter: blur(24px) saturate(180%);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  border: 1px solid oklch(1 0 0 / 0.12);
  box-shadow: inset 0 1px 0 oklch(1 0 0 / 0.15),
              inset 0 -1px 0 oklch(1 0 0 / 0.05),
              0 4px 32px oklch(0 0 0 / 0.12);
}
```

**Form anatomy:** label above, helper text in markup, error below, `gap-2` per block.

**Content quality [mandatory]:**
- No "John Doe", "Sarah Chan" — contextually realistic names only.
- No round numbers: use `47.2%`, `$12,847`, `+1 (312) 847-1928`.
- No startup slop: "Nexus", "Acme", "SyncFlow" banned.
- No filler copy: "Elevate", "Seamless", "Unleash", "Next-Gen" banned.
- No SVG egg avatars. Use picsum seeds with CSS clip-path.

---

## TOP 10 ANTI-PATTERNS [read before every output]

```
1.  NO cold #f9fafb default background — use warm #faf9f6 or #f5f4f0
2.  NO Inter font anywhere — use direction-matched font from Phase 4 table
3.  NO centered hero at DESIGN_VARIANCE > 4 — split screen or left-aligned
4.  NO 3-equal-column feature rows — bento, zig-zag, or horizontal scroll
5.  NO pure #000000 / #ffffff — use near-black #0f0e0d and warm off-whites
6.  NO animations without @media (prefers-reduced-motion: no-preference) gate
7.  NO Unsplash URLs — use https://picsum.photos/seed/{unique-string}/W/H
8.  NO outline: none without a replacement :focus-visible indicator
9.  NO trend-stacking — maximum 1 signature move per project, fully executed
10. NO h-screen — use min-h-[100dvh]
```

---

## PREFLIGHT CHECKLIST [run mentally before every code output]

**Tokens & Architecture**
- [ ] 3-tier token system in place? No raw hex in components?
- [ ] Next.js Client/Server boundaries correct?
- [ ] Package.json checked before any import?

**Visual**
- [ ] Warm background (not #f9fafb)?
- [ ] Only 1 accent color?
- [ ] Asymmetric/split layout at VARIANCE > 4?
- [ ] Bento radius `rounded-2xl`, not `rounded-[2.5rem]`?

**Typography**
- [ ] Fluid `clamp()` on all headings?
- [ ] `font-optical-sizing: auto` applied?
- [ ] Letter-spacing correct per scale?
- [ ] `max-width: 65ch` on paragraphs?

**Motion** (load references/motion.md before this section)
- [ ] Asymmetric timing: 150ms enter / 300ms exit on all hovers?
- [ ] ALL animations inside `prefers-reduced-motion: no-preference`?
- [ ] CSS scroll-driven tried before GSAP ScrollTrigger?
- [ ] Perpetual animations in isolated React.memo Client Components?
- [ ] `useEffect` cleanup functions on all animation code?

**Performance** (load references/performance.md before this section)
- [ ] `content-visibility: auto` on long off-screen sections?
- [ ] Skeleton shimmer using `background-attachment: fixed`?
- [ ] Images: `loading="lazy"` standard, `fetchpriority="high"` for LCP?
- [ ] Grain on fixed `pointer-events-none` pseudo-element only?

**Accessibility** (load references/accessibility.md before this section)
- [ ] `:focus-visible` double-ring on all interactive elements?
- [ ] APCA contrast checked at accessible-colors.com?
- [ ] All text in `rem`/`em`/`clamp()` — never `px`?

**States & Content**
- [ ] Loading, empty, error states all present?
- [ ] Organic data (no round numbers, no "John Doe")?
- [ ] Unique picsum seeds per image?
- [ ] Zero emojis?
