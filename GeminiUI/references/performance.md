# Performance System

---

## Image Optimization

### Next.js projects — use next/image, NOT raw <img>

```jsx
import Image from 'next/image';

// LCP / Hero image — priority prop = fetchpriority="high" + preload
<Image
  src="/hero.jpg"
  alt="Descriptive alt text"
  fill
  priority                                     // marks as LCP
  placeholder="blur"
  blurDataURL="data:image/webp;base64,..."    // 16×16 base64 thumbnail
  sizes="100vw"
  style={{ objectFit: 'cover' }}
/>

// Standard images — lazy by default in next/image
<Image
  src="/feature.jpg"
  alt="Feature description"
  width={800}
  height={600}
  sizes="(max-width: 768px) 100vw, 50vw"     // always specify sizes
/>
```

### HTML / vanilla projects — AVIF → WebP → JPEG fallback chain

```html
<!-- Hero / LCP image -->
<link rel="preload" as="image" href="hero.avif" type="image/avif">
<picture>
  <source srcset="hero.avif" type="image/avif">
  <source srcset="hero.webp" type="image/webp">
  <img src="hero.jpg"
       loading="eager"
       fetchpriority="high"
       decoding="async"
       alt="Descriptive alt text"
       width="1400"
       height="800">
</picture>

<!-- All other images — lazy load -->
<img src="image.jpg" loading="lazy" decoding="async"
     width="800" height="600" alt="...">
```

### Blur-up LQIP placeholder (HTML)

```html
<div class="img-wrapper" style="position:relative; overflow:hidden; aspect-ratio:16/9;">
  <!-- Tiny placeholder: 16×16px WebP, base64-encoded, ~200–600 bytes -->
  <img
    src="data:image/webp;base64,[base64-string]"
    aria-hidden="true"
    style="position:absolute; inset:0; width:100%; height:100%;
           object-fit:cover; filter:blur(20px); transform:scale(1.1);">
  <img
    src="full-res.avif" loading="lazy" decoding="async"
    alt="..." width="800" height="600"
    style="position:relative; width:100%; height:100%; object-fit:cover;"
    onload="this.previousElementSibling.style.opacity='0'">
</div>
```

**NEVER use Unsplash URLs.** Always: `https://picsum.photos/seed/{unique-string}/W/H`
Use a unique, descriptive seed per image: `/seed/hero-mountain/1400/900`.

---

## Font Loading

```html
<!-- In <head> — preload the critical display font only -->
<link rel="preload" href="/fonts/DisplayFont.woff2"
      as="font" type="font/woff2" crossorigin>
```

```css
@font-face {
  font-family: 'DisplayFont';
  src: url('/fonts/DisplayFont.woff2') format('woff2');
  font-display: swap;           /* swap = show fallback immediately, swap in when loaded */
  font-weight: 100 900;         /* variable font axis range */
  font-style: normal;
  unicode-range: U+0000-00FF;   /* Latin-only subset — reduces Inter from 95KB → 16KB */
}

/* For non-critical secondary fonts — optional prevents FOUT entirely */
@font-face {
  font-family: 'BodyFont';
  src: url('/fonts/BodyFont.woff2') format('woff2');
  font-display: optional;       /* won't cause layout shift if slow to load */
  font-weight: 400 700;
  unicode-range: U+0000-00FF;
}
```

---

## Skeleton Loading [unified shimmer — not per-element]

The critical technique: `background-attachment: fixed` makes the shimmer sweep
uniformly across ALL skeleton elements simultaneously rather than each independently.

```css
.skeleton {
  background: linear-gradient(
    90deg,
    var(--color-bg-subtle) 25%,
    var(--color-border-subtle) 50%,
    var(--color-bg-subtle) 75%
  );
  background-size: 200% 100%;
  background-attachment: fixed;   /* CRITICAL — unified sweep */
  animation: shimmer 1.5s ease-in-out infinite;
  border-radius: 4px;
}

@keyframes shimmer {
  from { background-position: 200% center; }
  to   { background-position: -200% center; }
}

/* Text skeleton lines — vary widths for realism */
.skeleton-line-full   { width: 100%; height: 1em; }
.skeleton-line-wide   { width: 90%;  height: 1em; }
.skeleton-line-medium { width: 80%;  height: 1em; }
.skeleton-line-short  { width: 65%;  height: 1em; }
/* Never use uniform 100% width — real text is always irregular */

/* Transition from skeleton to real content */
.content-loaded {
  animation: content-reveal 300ms ease-out both;
}
@keyframes content-reveal {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}
```

---

## Speculation Rules [near-instant page navigation — Chrome only, 2025+]

```html
<script type="speculationrules">
{
  "prerender": [
    {
      "where": { "href_matches": "/dashboard" },
      "eagerness": "conservative"
    }
  ],
  "prefetch": [
    {
      "where": {
        "and": [
          { "href_matches": "/*" },
          { "not": { "href_matches": "/logout" } },
          { "not": { "href_matches": "/checkout" } }
        ]
      },
      "eagerness": "moderate"
    }
  ]
}
</script>
```

Eagerness levels:
- `conservative` — triggers on mousedown (user clearly intending to click)
- `moderate` — triggers on hover 200ms
- `eager` — triggers when link enters viewport (use sparingly)

---

## GPU/DOM Performance Rules

```
Animate ONLY:    transform, opacity
Never animate:   top, left, right, bottom, width, height, margin, padding

will-change: transform  →  sparingly, only on actively animating elements
                            remove after animation completes to free GPU memory

Grain/noise filters → fixed, pointer-events-none ::before pseudo-element ONLY
                      NEVER on scrolling containers (continuous GPU repaint)

Z-index layers (use only these):
  Sticky nav:   10
  Dropdown:     20
  Modal:        50
  Toast:        100
  Cursor:       9999
```

---

## Optimistic UI

```jsx
// React 19: useOptimistic
// React 18 fallback: useState with try/catch rollback

// React 19:
const [optimisticLiked, addOptimisticLike] = useOptimistic(liked);

async function handleLike() {
  addOptimisticLike(!liked);     // UI updates instantly
  try {
    await updateLikeOnServer(!liked);
  } catch {
    // React 19 automatically rolls back optimistic state on throw
  }
}

// React 18 fallback:
const [localLiked, setLocalLiked] = useState(liked);

async function handleLike() {
  const previous = localLiked;
  setLocalLiked(!localLiked);   // optimistic update
  try {
    await updateLikeOnServer(!previous);
  } catch {
    setLocalLiked(previous);    // rollback on error
  }
}
```
