---
name: sidebar-polish
description: >-
  Polish and align app sidebars using a parametric token system (5 base knobs,
  derived spine alignment math, shared header/top-bar rhythm, touching rows, crisp section-fold motion,
  and collapse to an icon rail that keeps icons and rows in place). Use when building, auditing, or fixing misaligned
  sidebars, dashboards, or navigation panels.
---
# Sidebar Polish

Polish and align app sidebars using a parametric token system derived from five base knobs, two mirrored vertical spines, touching rows, and a shared header/top-bar midline.

Inspired by [@Nil_phy_dreamer](https://x.com/Nil_phy_dreamer/status/2127803589351641236) (CraftUI Flat Sidebar), with the collapse-to-icons rules from [@Nil_phy_dreamer [04/06]](https://x.com/Nil_phy_dreamer/status/2132768946386354509) (CraftUI Collapsible Sidebar) and [@karrisaarinen](https://x.com/karrisaarinen/status/2119321203076977020) (Linear rhythm & Apple HIG). Pairs with `collapsible-sidebar` when a sidebar also collapses to an icon rail.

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
- [ ] If the sidebar collapses to icons, it also passes the collapse checklist in section 6.5.

## 6. Collapsing to an Icon Rail

Source: [@Nil_phy_dreamer, "[04/06] Design engineering tip for sidebar"](https://x.com/Nil_phy_dreamer/status/2132768946386354509) and its video. The post's pitch: a collapsible sidebar that "comes with three variant" and has "one value to change, rest everything is adjusted automatically". It quotes the [01/06] flat-sidebar post that sections 1–5 are based on, so the collapse reuses the same knobs.

**The rule: only the width should change.** When the sidebar collapses to icons, the icons, rows, and header button must not drift off their spines, and rows must not move vertically.

### 6.1 The bad collapse vs. the good one

The video puts the same sidebar through two collapses side by side, with guide lines on the icon spine and through the Projects row. Its on-screen readout, "icons · button · rows moved":

| | Icons | Collapse button | Rows |
| --- | --- | --- | --- |
| Bad collapse | ends at `28` | ends at `32` | moved `24px` |
| Good collapse | stays at `24` | ends at `24` | moved `0px` |

What the frames show in the bad collapse (measured from frames, inferred causes):
- The collapsed rail is wider than `48px`, and the icons sit in its center (`28`), so they slide sideways off the `24px` spine.
- The collapse button does not land on the icon spine (`32`).
- The "Workspace" section heading is removed from the layout, so the rows under it jump up by the heading's `24px`.

In the good collapse, the heading text fades out but its space stays (inferred from the rows not moving), icons stay on `x_s = 24`, and the button ends on that same spine.

### 6.2 Derived collapsed geometry

All of it comes from the existing knobs. With `P = --sb-pad` and `h = --sb-row`:

| Value | Formula | `h 28` | `h 32` | `h 40` |
| --- | --- | --- | --- | --- |
| Collapsed width `W_c` | `h + 2P` (`--sidebar-width-icon`) | `44` | `48` | `56` |
| Icon spine, open or closed, `x_s` | `P + h / 2` | `22` | `24` | `28` |
| Collapsed row | `h × h` square | `28 × 28` | `32 × 32` | `40 × 40` |
| Collapse button center | `W − x_s` → `x_s` | `218 → 22` | `216 → 24` | `212 → 28` |

- The three variants are the three row heights `28`, `32`, and `40`. Change `--sb-row` and the collapsed width, icon spine, square rows, and button travel all follow.
- The collapsed row is a square of side `h`. With the row's collapsed width equal to `h` and its left edge at `P`, its center is `P + h/2 = x_s`, so the icon stays put and the active/hover pill becomes a square around it.
- Keep each row at its expanded inner width and let the sidebar clip it (`overflow: hidden`), so labels are cut off by the shrinking edge instead of reflowing or wrapping (inferred from the frames).

```css
.sidebar-root {
  /* already derived in section 2 */
  --sidebar-width-icon: calc(var(--sb-row) + 2 * var(--sb-pad)); /* h + 2P */
  --sb-spine: calc(var(--sb-pad) + var(--sb-row) / 2);           /* x_s */
}
.sidebar-root[data-collapsed="true"] .nav-row {
  width: var(--sb-row);          /* h × h square */
}
.sidebar-root .nav-row,
.sidebar-root .nav-label { white-space: nowrap; }
.sidebar-root { overflow: hidden; }
```

### 6.3 Labels, headings, counts

- **Labels fade, they keep their place.** Names and the brand label fade out without sliding, and they stay at `textX` while the width shrinks around them.
- **Section headings** fade the same way, but keep their height so the rows below do not move.
- **Counts:** open, the count sits on the right spine. Collapsed, it becomes a small dot on the top-right corner of the row's icon (seen in the good collapse; the bad one drops the count entirely).
- The linked CraftUI docs for this block add that each row's label doubles as its tooltip when collapsed, and that the icon is required because it is the only thing showing when collapsed.

### 6.4 Collapse motion

- **Width:** `200ms`, `ease-out`. The video's frame readout at 60fps (`200ms` = 12 frames) gives progress `f1 17ms 22%`, `f2 33ms 53%`, `f3 50ms 78%`, `f4 67ms 88%`, `f6 100ms 95%`, `f9 150ms 99%`, `f12 200ms 100%`. The curve is labeled "ease-out · moves on the first frame"; no cubic-bezier is shown.
- **Avoid ease-in-out for the width.** The video draws it as a dashed curve labeled "idles first, then rushes", so the sidebar lags behind the click and then jumps.
- **Closing:** names are gone in `150ms`, before the width lands at `200ms`.
- **Opening:** names fade back in over `150ms`.
- Reduced motion: follow section 4 (`transition: none`).

### 6.5 Collapse checklist

- [ ] Collapsed width equals `h + 2P` for the current `--sb-row` (`44`, `48`, or `56`).
- [ ] Every icon, the monogram, and the footer avatar stay on `x_s` while collapsing and when collapsed.
- [ ] The collapse button ends centered on `x_s`.
- [ ] Collapsed rows are `h × h` squares centered on their icons.
- [ ] Rows do not move vertically; section headings fade but keep their space.
- [ ] Labels fade in place with no slide, and are clipped rather than wrapped.
- [ ] Counts turn into a dot on the icon when collapsed.
- [ ] Width animates `200ms` ease-out; names fade `150ms`, finishing before the width on close.
