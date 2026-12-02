---
name: sidebar-polish
description: >-
  Polish and align app sidebars using a parametric token system (5 base knobs,
  derived spine alignment math, shared header/top-bar rhythm, touching rows, and
  crisp section-fold motion). Use when building, auditing, or fixing misaligned
  sidebars, dashboards, or navigation panels.
---
# Sidebar Polish

Polish and align app sidebars using a parametric token system derived from five base knobs, two mirrored vertical spines, touching rows, and a shared header/top-bar midline.

Inspired by [@Nil_phy_dreamer](https://x.com/Nil_phy_dreamer/status/2127803589351641236) (CraftUI Flat Sidebar) and [@karrisaarinen](https://x.com/karrisaarinen/status/2119321203076977020) (Linear rhythm & Apple HIG). Pairs with `collapsible-sidebar` when a sidebar also collapses to an icon rail.

## 1. The Five Alignment Rules

Before writing or refactoring any sidebar, audit it against these five invariants:

1. **Every icon shares one vertical spine.** Brand monogram, nav icons, and footer avatar center on the same X axis (`iconCenterX = pad + inset + icon/2`).
2. **Every label starts on one vertical edge.** Nav labels and section text start at the exact same X coordinate (`textX = iconCenterX + icon/2 + gap`).
3. **The right side mirrors the left.** Trailing icon buttons (search, compose, settings), count badges, and section chevrons center on `rightItemX = sidebarWidth - iconCenterX`.
4. **Rows touch; space groups them.** Keep `0px` gap between sibling rows inside a section so hover/active pills form a clean stack. Use section spacing (`--sb-section`) to separate groups.
5. **Header and top bar share one horizontal midline, and controls share one radius family.** Sidebar header, sidebar footer, and the adjacent main-view top bar all use `--sb-band` height (vertically centered with window traffic lights on desktop apps). Use one `--sb-radius` family across rows and icon buttons—never mix pill and sharp-square controls arbitrarily.

## 2. Five Base Knobs & Derived Tokens

Define **only five raw numbers** on the sidebar root. Every other dimension is computed from them so changing `--sb-row` (the primary density knob: `28px` compact, `32px` default, `40px` spacious) scales the entire sidebar without breaking alignment.

```css
.sidebar-root {
  /* Sidebar width (layout constant) */
  --sidebar-width: 15rem;        /* 240px */

  /* Five base knobs */
  --sb-pad: 0.5rem;              /* 8px  — outer padding of header, footer, groups */
  --sb-icon: 1rem;               /* 16px — icon, monogram, and count-column size */
  --sb-gap: 0.5rem;              /* 8px  — gap between icon and label */
  --sb-row: 2rem;                /* 32px — row height (primary "one knob" control) */
  --sb-radius: 0.375rem;         /* 6px  — shared row & control border radius */

  /* Derived tokens (never hardcode) */
  --sb-inset: calc((var(--sb-row) - var(--sb-icon)) / 2);      /* 8px  — matches vertical inset */
  --sb-band: calc(var(--sb-row) + 2 * var(--sb-pad));          /* 48px — header, footer & top bar */
  --sb-nudge: calc(var(--sb-icon) / 16);                       /* 1px  — optical shift for headings */
  --sb-section: calc(var(--sb-row) / 2);                       /* 16px — gap between nav groups */
  --sb-label: calc(var(--sb-row) - var(--sb-pad));             /* 24px — section heading height */
  --sidebar-width-icon: calc(var(--sb-row) + 2 * var(--sb-pad)); /* 48px — collapsed icon rail */
}
```

### Default Check (width `240px`, `--sb-row: 32px`)
- `iconCenterX` = `8 + 8 + 8` = **`24px`**
- `textX` = `24 + 8 + 8` = **`40px`**
- `rightItemX` = `240 - 24` = **`216px`**
- `bandHeight` = `32 + 16` = **`48px`** (midline at **`24px`** — matches main top bar)

Because `--sb-inset = (row - icon) / 2`, the horizontal distance from the row pill's left edge to the icon always equals its top/bottom distance inside the pill.

## 3. Region Recipes

Apply the derived tokens consistently to every region:

- **Header, footer, and adjacent page top bar:** `height: var(--sb-band); padding: var(--sb-pad);` (main top bar uses `height: var(--sb-band); padding-inline: var(--sb-pad);`).
- **Nav rows & workspace switcher:** `height: var(--sb-row); gap: var(--sb-gap); border-radius: var(--sb-radius); padding-inline: var(--sb-inset); padding-block: 0;`. Leading icon box is `width: var(--sb-icon); height: var(--sb-icon); flex-shrink: 0;`.
- **Group list:** `display: flex; flex-direction: column; gap: 0;` inside each group; stack groups with `gap: var(--sb-section); padding-top: max(0rem, calc(var(--sb-section) - var(--sb-pad))); padding-bottom: var(--sb-pad);` and group padding `padding-inline: var(--sb-pad);`.
- **Rows with a trailing count/badge:** add right padding `padding-right: calc(var(--sb-inset) + var(--sb-icon) + var(--sb-gap))` so long labels truncate cleanly before the count. Position the count at `right: var(--sb-inset); width: var(--sb-icon);` centered vertically, with `font-variant-numeric: tabular-nums`.
- **Trailing icon buttons (search, compose, settings):** hit target `width: var(--sb-row); height: var(--sb-row); border-radius: var(--sb-radius);` with glyph `width: var(--sb-icon); height: var(--sb-icon);`.
- **Section headings:** `height: var(--sb-label); padding-right: var(--sb-inset); padding-left: calc(var(--sb-inset) + var(--sb-nudge));` — the `1px` optical nudge aligns heading text with row labels. Place the collapse chevron on the right spine (`size: var(--sb-icon)`).
- **Proportional media marks:**
  - Workspace monogram box: `size: var(--sb-icon)`, `border-radius: calc(var(--sb-icon) / 4)` (`4px`), font size `calc(var(--sb-icon) * 0.625)` (`10px`), `line-height: 1`.
  - Color swatch (in place of icon): `size: calc(var(--sb-icon) * 0.875)` (`14px`), same `calc(var(--sb-icon) / 4)` radius, centered in the `--sb-icon` column.
  - Footer avatar: `size: calc(var(--sb-icon) * 1.5)` (`24px`), centered on the left spine (adjust row left inset or wrap in an aligned box so its center stays at `iconCenterX`).
- **Icons:** use a single stroke weight (e.g. `1.5px`) and fill the `--sb-icon` box (`size-full`).

## 4. Motion & Interaction

- **Row & button hover:** `transition-colors` only — no layout shift, no hover scale.
- **Section collapse/expand:** animate `height` and `opacity` at `200ms cubic-bezier(0.32, 0.72, 0, 1)` on open and `150ms` on close (using `@starting-style` / `[data-starting-style]` and `[data-ending-style]` from `height: 0; opacity: 0`).
- **Section chevron:** rotate `-90deg` → `0deg` over `200ms cubic-bezier(0.23, 1, 0.32, 1)`. On hover-capable pointers (`@media (hover: hover)`), fade chevron in over `150ms` on hover/focus-visible.
- **Reduced motion:** honor `@media (prefers-reduced-motion: reduce)` with `transition: none`.

## 5. Verification Checklist

Before signing off on a polished sidebar:
- [ ] All leading icons, monogram, and footer avatar share one exact `iconCenterX`.
- [ ] All nav labels start at one exact `textX` and truncate before any trailing count.
- [ ] All trailing actions, badges, and chevrons align on `rightItemX = W - iconCenterX`.
- [ ] Sibling rows inside a group have `0px` gap; sections separate via `--sb-section`.
- [ ] Sidebar header midline equals the main top bar midline (`--sb-band / 2`).
- [ ] Changing `--sb-row` between `28px`, `32px`, and `40px` keeps all five invariants intact with zero manual overrides.
