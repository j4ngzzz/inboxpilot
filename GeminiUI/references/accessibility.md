# Accessibility Gate
## Corporate Compliance — Non-Negotiable

---

## prefers-reduced-motion [wraps ALL animations — most critical rule]

**Default: no motion. Add motion only inside the no-preference query.**
Every GSAP timeline, every Framer variant, every CSS animation MUST be gated.
This is an ADA compliance requirement for corporate clients and prevents real harm
to users with vestibular disorders, epilepsy, and migraine sensitivity.

```css
/* BASE: motion off */
.animated-element {
  transition: none;
  animation: none;
}

/* MOTION: only for users who haven't requested reduction */
@media (prefers-reduced-motion: no-preference) {
  .animated-element {
    transition: transform var(--duration-exit) var(--ease-default),
                opacity   var(--duration-exit) var(--ease-default);
  }
}
```

```js
// Framer Motion — apply to every animated component
import { useReducedMotion } from 'framer-motion';

function AnimatedCard() {
  const shouldReduceMotion = useReducedMotion();

  const variants = shouldReduceMotion
    ? {
        hidden:  { opacity: 0 },
        visible: { opacity: 1, transition: { duration: 0.2 } }
      }
    : {
        hidden:  { opacity: 0, y: 24 },
        visible: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 120, damping: 15 } }
      };

  return <motion.div variants={variants} initial="hidden" animate="visible" />;
}
```

```js
// GSAP — check at animation initialization
const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

if (!prefersReducedMotion) {
  gsap.from('.headline', { yPercent: 110, skewY: 3, duration: 0.9, ease: 'power4.out' });
} else {
  gsap.from('.headline', { opacity: 0, duration: 0.3 });
}
```

**Safe animations — allowed even in reduced-motion mode:**
`opacity`, `color`, `background-color`, `border-color`, layout state transitions.
These communicate state without triggering vestibular symptoms.

**Must be gated (vestibular triggers):**
Translate, scale, rotate, parallax, canvas particle effects, auto-playing carousels,
infinite scroll animations, zoom effects.

---

## Focus Indicators [required on every interactive element]

Never remove outlines without replacing them. The double-ring pattern provides
visibility against any background color and works in Windows High Contrast Mode.

```css
/* Global focus indicator — applies to all interactive elements */
:focus-visible {
  outline: 3px solid transparent;      /* transparent outline for HCM */
  box-shadow:
    0 0 0 2px var(--color-bg),         /* inner ring: matches background = gap */
    0 0 0 4px var(--color-brand);      /* outer ring: brand color = visible */
  border-radius: 2px;                  /* soften corners without removing */
}

/* Button-specific — radius matches button shape */
.btn:focus-visible {
  outline: 3px solid transparent;
  box-shadow:
    0 0 0 2px var(--color-bg),
    0 0 0 4px var(--color-brand);
  border-radius: var(--btn-radius);
}

/* Skip link — first focusable element */
.skip-link {
  position: absolute;
  top: -100%;
  left: 1rem;
  padding: 0.5rem 1rem;
  background: var(--color-brand);
  color: var(--btn-primary-text);
  border-radius: 0 0 4px 4px;
  font-weight: 600;
  z-index: 9999;
  transition: top 0.2s;
}
.skip-link:focus { top: 0; }
```

---

## APCA Contrast [use alongside WCAG 2.x — verify at contrast.tools]

APCA (Advanced Perceptual Contrast Algorithm) accounts for font size + weight together,
unlike WCAG 2's simple ratio. This allows muted premium aesthetics to pass by
compensating with larger or bolder type.

**Verify at: contrast.tools (switch to APCA tab) or accessible-colors.com**

```
Body text     (14px / weight 400):  Lc 90+ required
Large columns (18px / weight 400):  Lc 75+ required
Content text  (24px / weight 400):  Lc 60+ required
Large headings (36px / weight 400): Lc 45+ required
UI components, logos:               Lc 30+ minimum
```

**Why this enables premium palettes:** WCAG 2 would fail a light gray on white.
APCA allows it if the text is 24px+ or bold — giving you the muted, sophisticated
tones that award-winning sites use while remaining accessible.

---

## Semantic HTML [structure before styling]

```html
<!-- Always include a skip link as the first focusable element -->
<a href="#main-content" class="skip-link">Skip to content</a>

<!-- Landmarks — one of each per page -->
<header role="banner">
  <nav aria-label="Main navigation">
    <ul role="list">
      <li><a href="/" aria-current="page">Home</a></li>
    </ul>
  </nav>
</header>

<main id="main-content">
  <!-- Page content -->
</main>

<footer role="contentinfo">
  <!-- Footer content -->
</footer>

<!-- Heading hierarchy — never skip levels -->
<h1>Page Title</h1>        <!-- only one h1 per page -->
  <h2>Section</h2>
    <h3>Subsection</h3>

<!-- Buttons vs links -->
<!-- Button: triggers an action (submit, toggle, open modal) -->
<button type="button" onclick="openModal()">Open</button>

<!-- Link: navigates to a URL -->
<a href="/about">About</a>

<!-- Never: <div onclick="..."> or <a href="javascript:void(0)"> -->
```

---

## ARIA Patterns [required for custom interactive components]

```html
<!-- Modal dialog -->
<dialog aria-labelledby="modal-title" aria-describedby="modal-desc">
  <h2 id="modal-title">Confirm Action</h2>
  <p id="modal-desc">This will permanently delete the item.</p>
  <button type="button" autofocus>Cancel</button>
  <button type="button">Delete</button>
</dialog>

<!-- Expandable accordion -->
<div class="accordion">
  <button
    aria-expanded="false"
    aria-controls="panel-1"
    id="btn-1">
    Section Title
  </button>
  <div id="panel-1" role="region" aria-labelledby="btn-1" hidden>
    Panel content
  </div>
</div>

<!-- Tab interface -->
<div role="tablist" aria-label="Dashboard sections">
  <button role="tab" aria-selected="true"  aria-controls="panel-overview" id="tab-overview">Overview</button>
  <button role="tab" aria-selected="false" aria-controls="panel-metrics"  id="tab-metrics" tabindex="-1">Metrics</button>
</div>
<div role="tabpanel" id="panel-overview" aria-labelledby="tab-overview"><!-- content --></div>
<div role="tabpanel" id="panel-metrics"  aria-labelledby="tab-metrics"  hidden><!-- content --></div>

<!-- Status messages (live regions) -->
<div role="status" aria-live="polite" aria-atomic="true">
  <!-- Inject success/update messages here dynamically -->
</div>
<div role="alert" aria-live="assertive">
  <!-- Inject error messages here — interrupts screen reader -->
</div>

<!-- Icon-only buttons — always label them -->
<button type="button" aria-label="Close dialog">
  <CloseIcon aria-hidden="true" />  {/* hide decorative icon from screen readers */}
</button>
```

---

## Typography Accessibility Minimums

```
Body text minimum:    16px (prevents iOS Safari auto-zoom on focus)
Line height:          1.5× minimum for body (source: WCAG 1.4.12)
Paragraph width:      max 65ch (45–75 character line length)
Letter spacing:       min 0.12em (source: WCAG 1.4.12)
Text resize:          200% without content loss — rem/em ONLY, never px for body text
```

```css
/* Accessible clamp() — rem + vw ensures browser zoom works */
/* CORRECT: */   font-size: clamp(1rem, 0.95rem + 0.25vw, 1.1rem);
/* BROKEN:  */   font-size: clamp(16px, 1vw + 14px, 18px);  /* px breaks zoom */
```
