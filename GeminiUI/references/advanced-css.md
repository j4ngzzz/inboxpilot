# Advanced CSS Arsenal

---

## Container Queries [component-level responsiveness]

Use `container-type: inline-size` — NEVER `size` (querying height causes layout loops).
Mental model: media queries = page/viewport level. Container queries = component level.
Components measure their own available space and adapt regardless of placement context.

```css
.card-wrapper {
  container-type: inline-size;
  container-name: card;  /* always name it — enables nested query scoping */
}

/* Component adapts based on its own width, not the viewport */
@container card (width > 420px) {
  .card-inner {
    display: grid;
    grid-template-columns: 1fr 2fr;
    gap: 1.5rem;
  }
}

@container card (width > 640px) {
  .card-inner { grid-template-columns: 1fr 3fr; }
  .card-title  { font-size: var(--text-2xl); }
}

/* Container query units — fluid typography within components */
.card-title { font-size: clamp(1rem, 5cqi, 1.5rem); }
/* cqi = container query inline (equivalent of vw but relative to container) */
```

---

## :has() [parent responds to child — replaces JavaScript for state-driven styling]

Production-ready: 90%+ global browser support (2025). Use it freely.

```css
/* Layout changes based on content presence */
.card:has(img)        { grid-template-columns: 1fr 2fr; }
.card:has(img.wide)   { grid-column: span 2; }

/* Selected state without JS */
.card:has(input:checked) {
  background: var(--color-brand-subtle);
  border-color: var(--color-brand);
}

/* Form validation styling without JS */
label:has(input:invalid:not(:placeholder-shown)) {
  color: var(--color-error);
}
.field:has(input:invalid:not(:placeholder-shown)) .helper-text {
  display: block;
  color: var(--color-error);
}

/* Dynamic grid based on child count */
.feature-grid:has(> :nth-child(3))  { grid-template-columns: repeat(3, 1fr); }
.feature-grid:has(> :nth-child(4))  { grid-template-columns: repeat(2, 1fr); }

/* Page-level scroll lock when modal/dialog open */
html:has(dialog[open])         { overflow: hidden; }
html:has(.drawer[aria-expanded="true"]) { overflow: hidden; }

/* Sibling styling — nav active state */
nav:has(a:hover) a:not(:hover) { opacity: 0.6; }
```

---

## @layer [specificity management for design systems]

Standard layer order for premium systems — declare at top of stylesheet:

```css
@layer reset, tokens, base, layouts, components, utilities, overrides;

/* Third-party CSS contained in a named layer — never overwrites system */
@import url("third-party.css") layer(vendor);
@import url("https://cdn.example.com/component.css") layer(vendor);

/* Usage: */
@layer tokens {
  :root { --color-brand: oklch(0.68 0.09 55); }
}

@layer components {
  .btn { background: var(--color-brand); }
}

@layer utilities {
  .sr-only { /* screen-reader-only utility */ }
}

@layer overrides {
  /* One-off overrides that must win — cleaner than !important */
  .btn-critical { background: var(--color-error); }
}
```

---

## Popover API + @starting-style [animated tooltips/dropdowns without JS state]

```html
<button popovertarget="info-panel" type="button">Open</button>
<div id="info-panel" popover role="tooltip">
  Content here
</div>
```

```css
#info-panel {
  /* Closed state (default) */
  opacity: 0;
  transform: translateY(8px) scale(0.97);
  transition:
    opacity    0.2s var(--ease-default),
    transform  0.2s var(--ease-default),
    display    0.2s allow-discrete,      /* enables display:none → block animation */
    overlay    0.2s allow-discrete;      /* enables overlay layer animation */
}

#info-panel:popover-open {
  opacity: 1;
  transform: translateY(0) scale(1);
}

/* Entry animation — defines where the element starts when becoming visible */
@starting-style {
  #info-panel:popover-open {
    opacity: 0;
    transform: translateY(8px) scale(0.97);
  }
}
```

---

## CSS Anchor Positioning [tooltips/dropdowns that follow their trigger]

```css
/* Step 1: Name the anchor element */
.trigger-button {
  anchor-name: --btn-anchor;
}

/* Step 2: Position relative to anchor */
.tooltip {
  position: absolute;
  position-anchor: --btn-anchor;
  position-area: top center;   /* "top center" | "bottom" | "left" | "right" etc. */
  margin-bottom: 8px;

  /* Automatic fallback if tooltip would clip viewport edge */
  position-try-fallbacks: flip-block, flip-inline, flip-block flip-inline;
}
```

---

## content-visibility [MANDATORY on long dashboard and content-heavy pages]

Single highest-impact CSS property for page rendering performance.
Up to 7× improvement by skipping off-screen render work entirely.

```css
.page-section {
  content-visibility: auto;

  /* Estimation guide — prevents layout shift when section becomes visible:
     Nav/Header:        contain-intrinsic-size: 0 80px;
     Hero/Full-screen:  contain-intrinsic-size: 0 100vh;
     Feature section:   contain-intrinsic-size: 0 600px;
     Bento grid:        contain-intrinsic-size: 0 800px;
     Testimonials:      contain-intrinsic-size: 0 400px;
     Footer:            contain-intrinsic-size: 0 300px;
  */
  contain-intrinsic-size: 0 600px;  /* estimate per section type above */
}
```

---

## Asymmetric Grid with grid-template-areas [DESIGN_VARIANCE 8–10]

```css
.hero-layout {
  display: grid;
  grid-template-columns: 2fr 1fr;
  grid-template-areas:
    "headline  media"
    "body      media"
    "cta       .    ";
  gap: var(--primitive-space-8);
  align-items: start;
}

.hero-layout .headline { grid-area: headline; }
.hero-layout .body     { grid-area: body; }
.hero-layout .cta      { grid-area: cta; }
.hero-layout .media    { grid-area: media; grid-row: 1 / span 3; }

/* Mobile collapse — required for all asymmetric layouts */
@media (max-width: 768px) {
  .hero-layout {
    grid-template-columns: 1fr;
    grid-template-areas: "media" "headline" "body" "cta";
  }
}
```

---

## Scroll Snap [horizontal carousels and slide-based sections]

```css
.carousel {
  display: flex;
  overflow-x: auto;
  scroll-snap-type: x mandatory;
  scroll-behavior: smooth;
  scrollbar-width: none;        /* Firefox */
  -ms-overflow-style: none;     /* IE/Edge */
  gap: var(--primitive-space-4);
  padding-inline: var(--primitive-space-6);
}

.carousel::-webkit-scrollbar { display: none; }  /* Chrome/Safari */

.carousel-item {
  scroll-snap-align: start;
  flex: 0 0 calc(100% - 3rem);   /* near-full width with peek */
  max-width: 480px;
}

@media (min-width: 768px) {
  .carousel-item { flex: 0 0 calc(50% - 1rem); }
}
```

---

## Fluid Spacing with clamp()

```css
/* Section padding that scales with viewport */
.section { padding-block: clamp(4rem, 10vw, 8rem); }

/* Gap that scales between breakpoints */
.feature-grid { gap: clamp(1rem, 3vw, 2rem); }

/* Responsive margin without media queries */
.hero-text { margin-bottom: clamp(1.5rem, 4vw, 3rem); }
```
