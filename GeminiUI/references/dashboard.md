# Dashboard & Data Visualization

---

## Typography for Data [apply when VISUAL_DENSITY > 6]

```css
/* Numbers must align vertically in columns — tabular-nums, not monospace */
.data-table td,
.metric-value,
.chart-label,
.stat-number {
  font-variant-numeric: tabular-nums;
  font-feature-settings: "tnum" 1;  /* fallback */
}
```

Dashboard type hierarchy:
```
KPI numbers:       var(--text-3xl) / weight 700
Section headers:   18px / weight 600
Chart titles:      16px / weight 600
Axis labels:       11–12px / weight 400 / color: var(--color-text-muted)
Table body:        13px / weight 400
```

Column alignment rules:
- Right-align ALL numeric columns. No exceptions.
- Left-align text columns.
- Center-align status badges and icons only.

Recommended font for data interfaces: Geist or Geist Mono (exceptional glyph
differentiation between 1/l/I and 0/O — critical for data readability).

---

## Chart Library Selection

| Context | Library | Why |
|---|---|---|
| Next.js / rapid shipping | shadcn/ui Charts (Recharts) | Best defaults, easy customization |
| Premium SaaS dashboard | Nivo | react-spring animations, multiple renderers |
| Enterprise / white-label | Highcharts | CSS styled mode, gradients, full a11y |
| Bespoke / creative data | D3.js | Only with senior developers — steep API |
| Performance-critical | amCharts 5 | Canvas-rendered, used by Apple and NASA |

---

## IBM Carbon Categorical Palette [apply in order for maximum contrast]

```
1st:  Purple 70   #6929C4
2nd:  Cyan 50     #1192E8
3rd:  Teal 70     #005D5D
4th:  Magenta 70  #9F1853
5th:  Red 50      #FA4D56
```

Rules:
- Maximum 5–7 categorical colors. Beyond that, use grouping or filtering.
- Single-metric charts: medium-dark blue `#4589FF` — universally liked, WCAG-safe, colorblind-safe.
- Blue + orange is the best colorblind-safe pairing for comparisons.
- Never use red + green as the only differentiator (8% of men have red-green color blindness).

---

## Premium Chart Styling [strip all default chrome]

```js
// Recharts / shadcn Charts
const chartConfig = {
  // No Y-axis line
  yAxis: { axisLine: false, tickLine: false },

  // Subtle horizontal gridlines only
  cartesianGrid: {
    strokeDasharray: "0",     // solid, not dashed
    stroke: "#E5E7EB",
    strokeWidth: 0.5,
    vertical: false           // horizontal only
  },

  // Bar styling
  bar: {
    radius: [4, 4, 0, 0],    // top corners only — 4–6px
    maxBarSize: 48
  },

  // Line styling
  line: {
    strokeWidth: 2.5,
    dot: false,               // dots hidden by default
    activeDot: { r: 4, strokeWidth: 2, stroke: "#fff" }  // appear on hover
  },

  // Area fill
  area: {
    fillOpacity: 0.12,        // subtle gradient — 10–15% opacity
    strokeWidth: 2.5
  },

  // Tooltip
  tooltip: {
    cursor: { stroke: "oklch(0 0 0 / 0.08)", strokeWidth: 1 },
    contentStyle: {
      background: "var(--color-surface-raised)",
      border: "1px solid var(--color-border)",
      borderRadius: "8px",
      boxShadow: "0 4px 24px oklch(0 0 0 / 0.12)"
    }
  }
};
```

---

## Cross-Filtering [elevates dashboards from reports to analytical instruments]

When clicking a chart element, all other charts dim non-related data to 30% opacity.
This interaction pattern transforms static visualization into exploration.

```jsx
const [activeCategory, setActiveCategory] = useState(null);

// On chart click:
const handleChartClick = (data) => {
  setActiveCategory(prev => prev === data.category ? null : data.category);
};

// On each chart item:
const opacity = activeCategory
  ? item.category === activeCategory ? 1 : 0.3
  : 1;

// Apply with a 200ms transition:
style={{ opacity, transition: 'opacity 200ms ease' }}
```

---

## KPI Card Design

```jsx
function KPICard({ label, value, change, trend }) {
  const isPositive = trend === 'up';

  return (
    <div style={{
      padding: 'var(--primitive-space-6)',
      background: 'var(--color-surface)',
      borderRadius: '12px',
      border: '1px solid var(--color-border-subtle)'
    }}>
      <p style={{
        fontSize: '12px', fontWeight: 500, letterSpacing: '0.08em',
        textTransform: 'uppercase', color: 'var(--color-text-muted)',
        marginBottom: '8px'
      }}>
        {label}
      </p>
      <p style={{
        fontSize: 'var(--text-3xl)', fontWeight: 700,
        fontVariantNumeric: 'tabular-nums',
        color: 'var(--color-text-primary)',
        lineHeight: 1.1, letterSpacing: '-0.02em'
      }}>
        {value}
      </p>
      <p style={{
        marginTop: '8px', fontSize: '13px',
        color: isPositive ? 'var(--color-success)' : 'var(--color-error)',
        fontVariantNumeric: 'tabular-nums'
      }}>
        {isPositive ? '↑' : '↓'} {change}
      </p>
    </div>
  );
}
```

---

## Data Table Patterns

```jsx
<table style={{ width: '100%', borderCollapse: 'collapse' }}>
  <thead>
    <tr style={{ borderBottom: '1px solid var(--color-border)' }}>
      <th style={{ textAlign: 'left',  padding: '12px 16px', fontSize: '12px',
                   fontWeight: 600, letterSpacing: '0.06em', textTransform: 'uppercase',
                   color: 'var(--color-text-muted)' }}>Name</th>
      <th style={{ textAlign: 'right', padding: '12px 16px', fontSize: '12px',
                   fontWeight: 600, letterSpacing: '0.06em', textTransform: 'uppercase',
                   color: 'var(--color-text-muted)' }}>Revenue</th>
    </tr>
  </thead>
  <tbody>
    {rows.map((row, i) => (
      <tr key={i} style={{ borderBottom: '1px solid var(--color-border-subtle)' }}>
        <td style={{ padding: '14px 16px', fontSize: '13px',
                     color: 'var(--color-text-primary)' }}>{row.name}</td>
        <td style={{ padding: '14px 16px', fontSize: '13px', textAlign: 'right',
                     fontVariantNumeric: 'tabular-nums',
                     color: 'var(--color-text-primary)' }}>{row.revenue}</td>
      </tr>
    ))}
  </tbody>
</table>
```
