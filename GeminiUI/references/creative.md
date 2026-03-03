# Creative Reference
## Bento Paradigm, Proactivity Patterns, and Creative Arsenal

---

## The Bento 2.0 Paradigm [SaaS dashboards and feature sections]

"Vercel-core precision meets editorial breathing room."

### Core Specs

```
Background:    var(--color-bg) — warm off-white, NEVER cold #f9fafb
Cards:         var(--color-surface) with 1px border var(--color-border-subtle)
Radius:        rounded-2xl (16px) or rounded-xl (12px)
               NEVER rounded-[2.5rem] — reads as iOS widget, not corporate premium
Shadow:        0 20px 60px -15px oklch(0 0 0 / 0.06)  (diffusion, not depth)
Padding:       p-6 (24px) or p-8 (32px) inside cards
Tile labels:   Outside and below — gallery style, not inside the card
Size rule:     Largest tile = most important content. NEVER equal-sized tiles.
Max tiles:     4–8 per section. Beyond 8 = visual noise.
Hover:         scale(1.02) over 200ms ease-out on desktop
```

### Bento Grid Layout

```css
.bento-grid {
  display: grid;
  gap: 1rem;              /* 16px gutter */
  grid-template-columns: repeat(12, 1fr);
}

/* Common asymmetric patterns: */
.bento-item-wide  { grid-column: span 8; }   /* 2/3 width */
.bento-item-narrow { grid-column: span 4; }  /* 1/3 width */
.bento-item-half  { grid-column: span 6; }   /* 1/2 width */
.bento-item-full  { grid-column: span 12; }  /* full width */

@media (max-width: 768px) {
  .bento-item-wide,
  .bento-item-narrow,
  .bento-item-half { grid-column: span 12; }
}
```

### The 5-Card Archetypes [concrete animation specs]

**1. Intelligent List** — AI task prioritization in real-time
```jsx
// Items swap positions using layoutId — simulates AI reordering
// Spring config: stiffness: 120, damping: 15 (smooth shift)
// Loop: swap two items every 2.5s using setInterval
// Wrap in React.memo + isolated 'use client' component
```

**2. Command Input** — Multi-step typewriter with processing state
```jsx
// Cycle through 3–4 complex prompts via typewriter effect
// Between prompts: show shimmer gradient "processing" bar
// Blinking cursor: blink-cursor animation, 0.7s step-start
// Spring: stiffness: 400, damping: 30 for the submit button press
```

**3. Live Status** — Breathing indicators + overshoot notification
```jsx
// Status dot: scale pulse animation, 2s ease-in-out infinite
// Badge: enters with stiffness: 400, damping: 25 (intentional overshoot)
// Badge: visible for 3s, exits with opacity fade + scale(0.8)
// useEffect timeout + AnimatePresence for the enter/exit cycle
```

**4. Data Stream** — Seamless infinite horizontal carousel
```jsx
// animate={{ x: ["0%", "-50%"] }}  // move half the duplicated track
// transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
// Content: duplicate the items array so loop is seamless
// Pause on hover: whileHover={{ animationPlayState: "paused" }}
```

**5. Focus Mode** — Staggered highlight + floating toolbar
```jsx
// Step 1: stagger-highlight text spans with background-color transition
//         delay: calc(var(--index) * 60ms), 400ms ease
// Step 2: AnimatePresence reveals floating toolbar
//         { y: 12 → 0, opacity: 0 → 1, spring: 120/15 }
// Toolbar: position sticky bottom with 8px gap below highlighted text
```

---

## Creative Proactivity Patterns

### Liquid Glass [refined recipe]
```css
.glass {
  background: oklch(1 0 0 / 0.08);
  backdrop-filter: blur(24px) saturate(180%);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  border: 1px solid oklch(1 0 0 / 0.12);         /* outer edge */
  box-shadow:
    inset 0  1px 0 oklch(1 0 0 / 0.15),          /* top highlight */
    inset 0 -1px 0 oklch(1 0 0 / 0.05),          /* bottom shadow */
    0 4px 32px oklch(0 0 0 / 0.12);              /* outer shadow */
}
/* Only use over complex backgrounds. On flat colors = gimmick. */
```

### SVG Noise Grain [universal premium texture]
```css
/* Apply to hero sections and premium surfaces */
.premium-surface { position: relative; }
.premium-surface::before {
  content: ''; position: absolute; inset: 0;
  pointer-events: none; z-index: 1;
  opacity: 0.045;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.65' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  background-size: 256px;
}
/* For fixed/sticky elements, use position: fixed and z-index: 100 */
```

### Canvas Blob [cursor-reactive organic background]
```js
// Use raw Canvas2D + simplex noise — NOT Paper.js
// Paper.js is a vector scene graph — wrong abstraction for raster blobs
// simplex-noise npm package: ~5KB vs Paper.js 240KB

import SimplexNoise from 'simplex-noise';

// Core pattern:
// 1. Draw N control points on a circle
// 2. Apply simplex noise offset to each point (time + mouse proximity)
// 3. Draw smooth bezier curve through all points
// 4. requestAnimationFrame loop — hardware accelerated canvas
// 5. Cursor push: reduce point radius near cursor position
// Cleanup: cancelAnimationFrame on component unmount
```

### Conic-Gradient Liquid Metal Button
```css
.liquid-metal-btn {
  position: relative;
  border-radius: 9999px;  /* pill shape */
  padding: 1px;           /* thickness of the gradient border */
  background: conic-gradient(
    from var(--angle, 0deg),
    #c0c0c0, #e8e8e8, #a0a0a0, #f0f0f0, #888, #c0c0c0
  );
  animation: spin-gradient 3s linear infinite;
}

.liquid-metal-btn-inner {
  background: var(--color-bg);
  border-radius: inherit;
  padding: 0.75rem 1.5rem;
}

@property --angle {
  syntax: '<angle>';
  inherits: false;
  initial-value: 0deg;
}

@keyframes spin-gradient {
  to { --angle: 360deg; }
}

/* Add chromatic aberration with a pseudo-element red/blue fringe */
.liquid-metal-btn::after {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: inherit;
  background: inherit;
  filter: blur(8px);
  opacity: 0.5;
  z-index: -1;
}
```

### Mesh Gradient Background
```css
.mesh-bg {
  background:
    radial-gradient(ellipse 60% 80% at 20% 30%, oklch(from var(--color-brand) 0.92 0.06 h / 0.6), transparent),
    radial-gradient(ellipse 80% 60% at 80% 70%, oklch(from var(--color-brand) 0.88 0.04 h / 0.4), transparent),
    radial-gradient(ellipse 50% 70% at 50% 20%, oklch(0.96 0.01 var(--primitive-hue-neutral) / 0.8), transparent),
    var(--color-bg);
  /* Always overlay with SVG grain — prevents color banding */
}
```

---

## Creative Arsenal — Pattern Library

Pull from here. Default to none of these — earn each choice.

### Navigation
- **Mac OS Dock Magnification** — nav-bar icons scale on hover with spring physics
- **Magnetic Buttons** — pull toward cursor via useMotionValue (see references/motion.md)
- **Dynamic Island** — pill that morphs to show status/alerts via layoutId
- **Gooey Menu** — sub-items detach viscously via SVG feTurbulence filter
- **Contextual Radial Menu** — circular menu expands at exact click coordinates
- **Mega Menu Reveal** — full-screen dropdown with stagger-fade content

### Hero & Layout Patterns
- **Asymmetric Split** — text left, asset right. ALWAYS. Stop centering.
- **Split Screen Scroll** — two halves slide opposing directions on scroll
- **Curtain Reveal** — hero sections part like a stage curtain on scroll
- **Sticky Scroll Stack** — cards physically stack over each other
- **Horizontal Scroll Hijack** — vertical scroll translates to horizontal pan
- **Zoom Parallax** — central element zooms in/out with scroll depth

### Card & Container Effects
- **Parallax Tilt Card** — 3D perspective tilt tracking cursor coordinates
- **Spotlight Border Card** — card border illuminates directly under cursor
- **Holographic Foil Card** — iridescent rainbow shift on hover
- **Morphing Modal** — button expands into full-screen dialog via layoutId
- **Tinder Swipe Stack** — physical swipe-away card deck

### Typography Effects
- **SplitText Mask Reveal** — lines animate up from clip boundary with skewY
  (see references/motion.md for the required CSS + JS pattern)
- **Text Mask Reveal** — oversized type as a transparent window to a video
- **Kinetic Marquee** — infinite text band, reverses on scroll, accelerates on hover
- **Text Scramble** — Matrix-style character decode on load or hover
- **Circular Text Path** — text curved along a spinning SVG arc
- **Gradient Stroke Animation** — outlined text with animated gradient stroke

### Scroll Animation Patterns
- **Scroll Progress Path** — SVG line draws itself with scroll position
- **Locomotive Scroll Sequence** — media framerate tied to scrollbar position
- **Liquid Swipe Transition** — page transition wipes like viscous liquid (Barba.js)

### Background Systems
- **Canvas Blob** — cursor-reactive simplex noise organic shape (raw Canvas2D)
- **Mesh Gradient** — overlapping radial gradients with SVG grain overlay
- **Liquid Metal Border** — conic-gradient spinning on pill shape
- **Three.js WebGL** — for full 3D scene backgrounds ONLY. Isolated canvas.

### Micro-Interactions
- **Particle Explosion CTA** — button shatters on success action
- **Directional Hover Fill** — fill enters from cursor's arrival direction
- **Ripple Click** — wave from exact click coordinates (not center)
- **Animated SVG Line Draw** — paths draw their own contours
- **Skeleton Shimmer** — unified sweep via background-attachment: fixed
- **Lens Blur Depth** — background blurs to highlight foreground action

---

## Anti-Patterns Specific to Creative Work

```
❌ Glassmorphism on flat/plain backgrounds — only works over complex imagery
❌ Aurora gradients as prominent vibrant backgrounds — use as slow ambient (60s+ cycle)
❌ Claymorphism — playful/children's aesthetic, never corporate or enterprise
❌ Neumorphism on light pages — near-invisible contrast (literal accessibility failure)
❌ Paper.js for blob effects — 240KB scene graph for a raster job, use Canvas2D
❌ GSAP + Framer Motion in the same component tree — pick one per page
❌ Trend-stacking — glassmorphism + bento + aurora + kinetic type + custom cursor
   on one page signals Dribbble browsing, not senior creative direction
❌ Every element animated — when everything moves, nothing matters
```

**The one rule:** Pick your signature move. Execute it to a level that makes the
rest of the page look like it was designed around it. That's what wins Awwwards.
