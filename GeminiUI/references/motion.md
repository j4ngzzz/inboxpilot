# Motion & Animation Engine

---

## Asymmetric Timing [THE single highest-impact pattern — apply everywhere]

**Enter: 150ms. Exit: 300ms. Always. No exceptions.**

```css
.interactive {
  transition:
    transform var(--duration-enter) var(--ease-default),
    opacity   var(--duration-enter) var(--ease-default),
    box-shadow var(--duration-enter) var(--ease-default);
}
.interactive:hover {
  transition-duration: var(--duration-exit);  /* slows on exit = premium weight */
}
```

---

## Button Feedback Stack [mandatory on all CTAs]

```css
.btn {
  transition: transform 150ms var(--ease-default),
              box-shadow 150ms var(--ease-default);
}
.btn:hover  {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px oklch(0 0 0 / 0.15);
  transition-duration: var(--duration-exit);
}
.btn:active {
  transform: scale(0.97) translateY(0);
  transition-duration: 80ms;
}
```

---

## Spring Physics — Three Configs by Context

```js
// 1. Snappy UI feedback (toggles, badges, notifications, alerts)
{ type: "spring", stiffness: 400, damping: 30 }

// 2. Smooth layout shifts (bento resize, list reorder, drawer expand)
{ type: "spring", stiffness: 120, damping: 15 }

// 3. Gentle settling (modals, page-level reveals, full-screen transitions)
{ type: "spring", stiffness: 100, damping: 20, mass: 0.5 }
```

---

## CSS Scroll-Driven Animations [TRY FIRST before any JS scroll library]

Runs on the compositor thread — zero main-thread cost, fundamentally smoother
than JavaScript scroll listeners. Use for MOTION_INTENSITY 4–7.

```css
/* Progressive enhancement wrapper — required */
@supports (animation-timeline: scroll()) {

  /* Viewport-entry reveal — fades in as element enters viewport */
  .reveal {
    animation: fade-up linear both;
    animation-timeline: view();
    animation-range: entry 0% entry 35%;
  }

  /* Staggered reveal for lists */
  .reveal-stagger:nth-child(1) { animation-delay: 0ms; }
  .reveal-stagger:nth-child(2) { animation-delay: 80ms; }
  .reveal-stagger:nth-child(3) { animation-delay: 160ms; }

  /* Scroll progress bar */
  .progress-bar {
    animation: grow-x linear;
    animation-timeline: scroll(root);
    transform-origin: left;
  }

  /* Parallax image */
  .parallax-img {
    animation: parallax-shift linear both;
    animation-timeline: view();
    animation-range: entry -20% exit 20%;
  }
}

@keyframes fade-up {
  from { opacity: 0; transform: translateY(24px); }
  to   { opacity: 1; transform: translateY(0); }
}
@keyframes grow-x {
  from { transform: scaleX(0); }
  to   { transform: scaleX(1); }
}
@keyframes parallax-shift {
  from { transform: translateY(40px); }
  to   { transform: translateY(-40px); }
}
```

---

## CSS-Only Spring Easing [no JS required]

Use `linear()` with 50+ stops to replicate spring physics on the compositor.
Generate values at: **css-spring-easing-generator.netlify.app**

```css
:root {
  /* Snappy spring — equivalent to stiffness:400/damping:30 */
  --spring-snappy: linear(
    0, 0.006, 0.025 2.8%, 0.101 6.1%, 0.539 13.7%, 0.721 16.9%,
    0.849 20.4%, 0.938 23.8%, 0.994 27.1%, 1.016 29.1%, 1.029, 1.032 35.5%,
    1.026 39.9%, 1 47.3%, 0.99 55.8%, 0.998 72.2%, 1
  );

  /* Gentle spring — equivalent to stiffness:100/damping:20 */
  --spring-gentle: linear(
    0, 0.004, 0.016, 0.035, 0.063, 0.098 11.2%, 0.224 17.6%,
    0.545 29.8%, 0.795 39.6%, 0.946 49.5%, 1.012 53.9%, 1.036,
    1.046 61.4%, 1.042, 1.023 72.1%, 1.004 83.2%, 0.999 87.5%, 1
  );
}

/* Use as a CSS easing value: */
.badge { transition: transform 600ms var(--spring-snappy); }
```

---

## View Transitions API [default for multi-page Next.js / MPA projects]

```css
/* globals.css — enables cross-document transitions */
@view-transition { navigation: auto; }

/* Tag shared elements for morphing */
.hero-image    { view-transition-name: hero-img; }
.product-title { view-transition-name: product-title; }

/* Lists: match-element auto-generates unique names — no manual naming */
.card-item { view-transition-name: match-element; }

/* Custom transition animation */
::view-transition-old(hero-img) {
  animation: 300ms ease-out both fade-out;
}
::view-transition-new(hero-img) {
  animation: 300ms ease-out both fade-in;
}
```

---

## GSAP [MOTION_INTENSITY 8–10 only]

**ISOLATION LAW: GSAP and Framer Motion NEVER coexist in the same component tree.**
- Framer Motion → React UI interactions, bento components, micro-interactions.
- GSAP → full-page scroll narratives, canvas backgrounds, hero text reveals.
- Always wrap in `useEffect` with cleanup: `return () => ctx.revert()`.

### SplitText Mask Reveal [the premium text animation]

```css
/* Required CSS — must be present or animation breaks visually */
.line-wrap {
  overflow: clip;         /* clips animated lines within bounds */
  display: block;
  will-change: transform;
}
```

```js
gsap.registerPlugin(SplitText, ScrollTrigger);

const split = new SplitText(".headline", {
  type: "lines",
  linesClass: "line-wrap"  /* applies the clip wrapper to each line */
});

gsap.from(split.lines, {
  yPercent: 110,    /* starts below the clip boundary */
  skewY: 3,
  stagger: 0.08,
  duration: 0.9,
  ease: "power4.out",
  scrollTrigger: {
    trigger: ".headline",
    start: "top 85%"
  }
});

// Cleanup in useEffect:
// return () => { split.revert(); ScrollTrigger.getAll().forEach(t => t.kill()); }
```

### Stagger Orchestration

```js
gsap.from(".card", {
  opacity: 0,
  y: 40,
  stagger: { each: 0.08, from: "start" },  // "center" | "edges" | "random"
  duration: 0.6,
  ease: "power3.out",
  scrollTrigger: { trigger: ".cards", start: "top 75%" }
});
```

### Lenis + GSAP ScrollTrigger Integration [MOTION_INTENSITY 8–10]

```js
// Always pair when using both — prevents scroll desync
const lenis = new Lenis();

lenis.on('scroll', ScrollTrigger.update);

gsap.ticker.add((time) => {
  lenis.raf(time * 1000);  // converts GSAP seconds to ms
});

gsap.ticker.lagSmoothing(0);  // prevents GSAP lag compensation from interfering

// Add prefers-reduced-motion gate:
if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  lenis.destroy();  // disable smooth scroll for motion-sensitive users
}
```

---

## Framer Motion Architectural Rules

```js
// Magnetic button — NEVER useState for this (causes re-render on every pixel)
const x = useMotionValue(0);
const y = useMotionValue(0);
const springX = useSpring(x, { stiffness: 150, damping: 15 });
const springY = useSpring(y, { stiffness: 150, damping: 15 });

const handleMouseMove = (e) => {
  const rect = ref.current.getBoundingClientRect();
  x.set((e.clientX - (rect.left + rect.width / 2)) * 0.3);
  y.set((e.clientY - (rect.top + rect.height / 2)) * 0.3);
};
const handleMouseLeave = () => { x.set(0); y.set(0); };
```

```js
// Stagger — parent and children MUST be in the same Client Component tree
const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.08, delayChildren: 0.1 } }
};
const itemVariants = {
  hidden:  { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 120, damping: 15 } }
};
// Always gate: const shouldReduce = useReducedMotion();
// If shouldReduce, use opacity-only variants.
```

Key rules:
- `<AnimatePresence>` wraps all conditionally rendered lists.
- `layout` + `layoutId` props on all resize/reorder/shared elements.
- Perpetual animations: `React.memo` + isolated Client Component. Never parent layout.

---

## Custom Cursor [MOTION_INTENSITY 7–10, desktop only]

**RULE:** `cursor: none` with a full JS replacement is banned (accessibility, performance).
**Permitted:** a small fixed element following the cursor via `useMotionValue` with
`mix-blend-mode: difference`. The OS cursor shape is never replaced.

```jsx
'use client';
import { useEffect } from 'react';
import { motion, useMotionValue, useSpring } from 'framer-motion';

export default function PremiumCursor() {
  const x = useMotionValue(-100);
  const y = useMotionValue(-100);
  const springX = useSpring(x, { stiffness: 500, damping: 40 });
  const springY = useSpring(y, { stiffness: 500, damping: 40 });

  useEffect(() => {
    const move = (e) => { x.set(e.clientX - 8); y.set(e.clientY - 8); };
    window.addEventListener('mousemove', move);
    return () => window.removeEventListener('mousemove', move);
  }, []);

  return (
    <motion.div
      className="fixed w-4 h-4 rounded-full bg-white pointer-events-none z-[9999]"
      style={{ x: springX, y: springY, mixBlendMode: 'difference' }}
    />
  );
}
```

---

## Barba.js Page Transitions [multi-page sites, MOTION_INTENSITY 8–10]

```js
import barba from '@barba/core';
import gsap from 'gsap';

barba.init({
  transitions: [{
    name: 'fade',
    leave(data) {
      return gsap.to(data.current.container, { opacity: 0, duration: 0.4, ease: 'power2.in' });
    },
    enter(data) {
      return gsap.from(data.next.container, { opacity: 0, y: 20, duration: 0.5, ease: 'power4.out' });
    }
  }]
});
```

---

## Reduced Motion — Gate ALL animations

```css
/* Default: no motion */
.animated { transition: none; animation: none; }

/* Motion only for users who haven't requested reduction */
@media (prefers-reduced-motion: no-preference) {
  .animated {
    transition: transform var(--duration-exit) var(--ease-default);
  }
}
```

```js
// Framer Motion gate
const shouldReduceMotion = useReducedMotion();

const variants = shouldReduceMotion
  ? { hidden: { opacity: 0 }, visible: { opacity: 1 } }
  : { hidden: { opacity: 0, y: 24 }, visible: { opacity: 1, y: 0 } };
```

**Safe always (no gate needed):** `opacity`, `color`, `background-color`,
layout state transitions. These aid comprehension and are not vestibular triggers.

**Always gated:** parallax, translate, scale, rotate, canvas effects, auto-carousels.
