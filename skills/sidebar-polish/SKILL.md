---
name: sidebar-polish
description: >-
  Use when building any app sidebar or navigation panel from scratch, or when
  polishing, auditing, or fixing an existing one. Builds a parametric token
  system from 5 base knobs: one spine for every icon, derived alignment math,
  mirrored right-side spine, shared header/top-bar rhythm, touching rows,
  section-fold motion, and collapse to an icon rail that keeps icons and rows
  in place.
---
# Sidebar Polish

Two jobs, one result: build a new sidebar that is right the first time, or polish an existing one until it is. Both follow the same tokens and end at the same checklists.

Credits: [@Nil_phy_dreamer 01/06](https://x.com/Nil_phy_dreamer/status/2127803589351641236), [@Nil_phy_dreamer 04/06](https://x.com/Nil_phy_dreamer/status/2132768946386354509), [@karrisaarinen](https://x.com/karrisaarinen/status/2119321203076977020). Label fade mechanics, collapsed a11y, and heavy-layout collapse live in `collapsible-sidebar`.

## Workflow

**Building new**
1. Put the five knobs and derived tokens (section 2) on the app shell that holds the sidebar and the main top bar. Pick `--sb-row`: `28px` compact, `32px` default, `40px` spacious.
2. Build every region from the recipes (section 3). Never write a raw px offset that a token can express.
3. Add motion (section 4).
4. If the sidebar collapses to an icon rail, apply section 6.
5. Run the checklist in section 5, and section 6.5 if it collapses.

**Polishing existing**
1. Measure the current layout in the DOM: the center X of every icon, monogram, and avatar; the left edge of every label; the center X of trailing buttons, counts, and chevrons; row gaps; header and top-bar heights.
2. Map the measured numbers to the five knobs (section 2), then replace every raw number with its token.
3. Fix each region against the recipes (section 3) until all five rules in section 1 hold.
4. Check motion (section 4), and collapse if it collapses (section 6).
5. Run the checklist in section 5, and section 6.5 if it collapses.

## 1. The Five Alignment Rules

1. **Every icon shares one vertical spine.** Brand monogram, nav icons, and footer avatar center on the spine: `--sb-spine = pad + inset + icon/2 = pad + row/2`.
2. **Every label starts on one vertical edge.** Nav labels start at the exact same X coordinate (`textX = spine + icon/2 + gap`). Section heading text aligns with the left edge of the icon column (`pad + inset`), so the heading reads as the opener of its group and the labels sit indented under it.
3. **The right side mirrors the left.** Trailing icon buttons (search, compose, settings), count badges, section chevrons, and the collapse button center on `rightItemX = sidebarWidth - spine`.
4. **Rows touch; space groups them.** Keep `0px` gap between sibling rows inside a section, so hover/active pills stack into one continuous column. Use section spacing (`--sb-section`) to separate groups.
5. **Header and top bar share one horizontal midline, and controls share one radius family.** Sidebar header, sidebar footer, and the adjacent main-view top bar all use `--sb-band` height (vertically centered with window traffic lights on desktop apps). Use one `--sb-radius` for every row and icon button; never mix pill and sharp-square controls.

## 2. Five Base Knobs & Derived Tokens

Define **only five raw numbers** on the app shell that contains the sidebar and the adjacent top bar, so the top bar inherits `--sb-band`. Tokens set on the sidebar root do not reach the top bar. Every other dimension is computed from them so changing `--sb-row` scales the entire sidebar without breaking alignment.

```css
.app-shell {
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
  --sb-spine: calc(var(--sb-pad) + var(--sb-row) / 2);         /* 24px — the one icon spine */
  --sb-band: calc(var(--sb-row) + 2 * var(--sb-pad));          /* 48px — header, footer & top bar */
  --sb-nudge: calc(var(--sb-icon) / 16);                       /* 1px  — optical shift for headings */
  --sb-section: calc(var(--sb-row) / 2);                       /* 16px — gap between nav groups */
  --sb-label: calc(var(--sb-row) - var(--sb-pad));             /* 24px — section heading height */
  --sidebar-width-icon: calc(var(--sb-row) + 2 * var(--sb-pad)); /* 48px — collapsed icon rail */
}
```

### Default Check (width `240px`, `--sb-row: 32px`)
- spine = `8 + 8 + 8` = **`24px`**
- `textX` = `24 + 8 + 8` = **`40px`**
- `rightItemX` = `240 - 24` = **`216px`**
- band height = `32 + 16` = **`48px`** (midline at **`24px`**, matches main top bar)

Because `--sb-inset = (row - icon) / 2`, the horizontal distance from the row pill's left edge to the icon always equals its top/bottom distance inside the pill.

## 3. Region Recipes

- **Header, footer, and adjacent page top bar:** `height: var(--sb-band); padding: var(--sb-pad);` (main top bar uses `height: var(--sb-band); padding-inline: var(--sb-pad);`).
- **Nav rows & workspace switcher:** `height: var(--sb-row); gap: var(--sb-gap); border-radius: var(--sb-radius); padding-inline: var(--sb-inset); padding-block: 0;`. Leading icon box is `width: var(--sb-icon); height: var(--sb-icon); flex-shrink: 0;`.
- **Group list:** `display: flex; flex-direction: column; gap: 0;` inside each group; stack groups with `gap: var(--sb-section); padding-top: max(0rem, calc(var(--sb-section) - var(--sb-pad))); padding-bottom: var(--sb-pad);` and group padding `padding-inline: var(--sb-pad);`.
- **Nav scroll area:** the scrolling list gets `overflow-x: clip; overflow-y: auto;`. Never put `overflow: hidden` on the sidebar root, because it cuts off focus rings and tooltips that extend past the rail. The scroll area's inline padding (`--sb-pad`, `8px`) leaves room for a `2px` ring with `2px` offset. Render tooltips outside the scroll area (portal or fixed), or the clip cuts them.
- **Rows with a trailing count/badge:** add right padding `padding-right: calc(var(--sb-inset) + var(--sb-icon) + var(--sb-gap))` so long labels truncate cleanly before the count. Position the count at `right: var(--sb-inset); width: var(--sb-icon);` centered vertically, with `font-variant-numeric: tabular-nums`.
- **Trailing icon buttons (search, compose, settings, collapse):** hit target `width: var(--sb-row); height: var(--sb-row); border-radius: var(--sb-radius);` with glyph `width: var(--sb-icon); height: var(--sb-icon);`. The collapse button is `position: absolute; top: var(--sb-pad); left: calc(100% - var(--sb-pad) - var(--sb-row));` on the header (`position: relative`). `100%` is the header width, so the button rides the right edge while the width animates and lands on the spine when collapsed. `margin-left: auto` also puts a trailing button on `rightItemX` when open, but it leaves the button at the right edge when collapsed, off the spine.
- **Section headings:** `height: var(--sb-label); padding-right: var(--sb-inset); padding-left: calc(var(--sb-inset) + var(--sb-nudge));` — heading text aligns with the icon column's left edge (`pad + inset`), the Linear/CraftUI pattern. The `1px` nudge is optical: a glyph's left side bearing makes text look inset next to an icon's hard edge. Place the collapse chevron on the right spine (`size: var(--sb-icon)`).
- **Proportional media marks:**
  - Workspace monogram box: `size: var(--sb-icon)`, `border-radius: calc(var(--sb-icon) / 4)` (`4px`), font size `calc(var(--sb-icon) * 0.625)` (`10px`), `line-height: 1`.
  - Color swatch (in place of icon): `size: calc(var(--sb-icon) * 0.875)` (`14px`), same `calc(var(--sb-icon) / 4)` radius, centered in the `--sb-icon` column.
  - Footer avatar: `size: var(--sb-icon)` (`16px`), `border-radius: 50%`, initials at `font-size: calc(var(--sb-icon) * 0.5)` (`8px`), `line-height: 1`. Give the footer row the same left padding as a nav row, `padding-left: var(--sb-inset)`, inside the footer's `padding: var(--sb-pad)`, and the same `gap: var(--sb-gap)`. The avatar then fills the icon column: its center lands on the spine (`pad + inset + icon/2`), and the footer name starts on `textX` (`spine + icon/2 + gap`), at `38`, `40`, and `44` for `--sb-row` `28`, `32`, and `40`. Never make the avatar larger than the icon: a centered avatar wider than the icon pushes the name past `textX` (a `24px` avatar put it `4px` off). Never pull the name back with a wrapper, a transform, or a negative margin.
- **Icons:** use a `1.5px` stroke on every icon, and fill the `--sb-icon` box (`size-full`).

## 4. Motion & Interaction

- **Row & button hover:** `transition-colors` only, so the layout never shifts under the pointer. No hover scale.
- **Section collapse/expand:** animate `height` and `opacity` at `200ms cubic-bezier(0.32, 0.72, 0, 1)` on open and `150ms` on close (using `@starting-style` / `[data-starting-style]` and `[data-ending-style]` from `height: 0; opacity: 0`).
- **Section chevron:** rotate `-90deg` → `0deg` over `200ms cubic-bezier(0.23, 1, 0.32, 1)`. On hover-capable pointers (`@media (hover: hover)`), fade chevron in over `150ms` on hover/focus-visible.
- **Reduced motion:** honor `@media (prefers-reduced-motion: reduce)` with `transition: none`.

## 5. Verification Checklist

- [ ] All leading icons, monogram, and footer avatar share one exact spine (`--sb-spine`).
- [ ] All nav labels, the brand label, and the footer name start at one exact `textX` and truncate before any trailing count.
- [ ] All trailing actions, badges, chevrons, and the collapse button align on `rightItemX = W - spine`.
- [ ] Sibling rows inside a group have `0px` gap; sections separate via `--sb-section`.
- [ ] Sidebar header midline equals the main top bar midline (`--sb-band / 2`).
- [ ] Changing `--sb-row` between `28px`, `32px`, and `40px` keeps all five invariants intact with zero manual overrides.
- [ ] If the sidebar collapses to icons, it also passes the collapse checklist in section 6.5.

## 6. Collapsing to an Icon Rail

Source: [@Nil_phy_dreamer 04/06](https://x.com/Nil_phy_dreamer/status/2132768946386354509) and its video. Where the video does not explain a cause, the cause is inferred from measuring its frames.

**The rule: only the width should change.** Collapsing never moves an icon off the spine, the collapse button ends on the spine, and no row moves vertically.

For label fade mechanics (`transition-behavior: allow-discrete`, `@starting-style`), collapsed-rail a11y (`aria-label`, `title`, toggle `aria-expanded`), and the `transform` alternative for heavy layouts, follow `collapsible-sidebar`.

### 6.1 Failure modes to check

- Icons drift off the spine when collapsed (the bad example ended at `28` instead of `24`).
- The collapse button does not land on the spine (bad example: `32` instead of `24`).
- Rows jump up when a section heading leaves the layout (bad example: `24px`, the heading height).
- The count disappears instead of becoming a dot on the icon.

### 6.2 Derived collapsed geometry

With `P = --sb-pad` and `h = --sb-row`:

| Value | Formula | `h 28` | `h 32` | `h 40` |
| --- | --- | --- | --- | --- |
| Collapsed width | `h + 2P` (`--sidebar-width-icon`) | `44` | `48` | `56` |
| Spine, open or closed | `P + h / 2` (`--sb-spine`) | `22` | `24` | `28` |
| Collapsed row | `h × h` square | `28 × 28` | `32 × 32` | `40 × 40` |
| Collapse button center | `W − spine` → `spine` | `218 → 22` | `216 → 24` | `212 → 28` |

- Change `--sb-row` and the collapsed width, spine, square rows, and button travel all follow. Never hardcode a collapsed size.
- The collapsed row is a square of side `h` whose left edge stays at `P`, so its center is `P + h/2`, on the spine, and the active/hover pill becomes a square around the icon.
- Rows are `width: 100%` of the nav scroll area, so they shrink with the sidebar; never give them a fixed inner width, or the collapsed pill cannot become an `h × h` square. Labels stay on one line (`white-space: nowrap`) and are clipped by the row (`overflow: hidden`) and the nav scroll area, so they never reflow or wrap.

```css
.sidebar-root { width: var(--sidebar-width); transition: width 200ms cubic-bezier(0.23, 1, 0.32, 1); }
.sidebar-root[data-collapsed="true"] { width: var(--sidebar-width-icon); }
.sidebar-root .nav-scroll { overflow-x: clip; overflow-y: auto; }
.sidebar-root .nav-row { width: 100%; overflow: hidden; }  /* shrinks with the sidebar; h × h when collapsed */
.sidebar-root .nav-row,
.sidebar-root .nav-label { white-space: nowrap; }
.sidebar-header { position: relative; }
.sidebar-header .collapse-btn { position: absolute; top: var(--sb-pad); left: calc(100% - var(--sb-pad) - var(--sb-row)); }
.sidebar-header .brand-row { transition: opacity 150ms ease-out; }
.sidebar-root[data-collapsed="true"] .sidebar-header .brand-row { opacity: 0; }
```

### 6.3 Collapse decision tree

- **Section heading** → always keep its height and fade only the text, so rows never move vertically.
- **Label** → fade it in place, and let the sidebar width clip it; never wrap it.
  - Label must also leave the layout (for example it would still take focus or be read as layout) → use the `allow-discrete` `display: none` pattern from `collapsible-sidebar`.
- **Count** → when collapsed, show it as a dot on the top-right corner of the row's icon.
  - Count is zero or not actionable → hide it when collapsed. *Judgment call: the source only shows a count of 4 becoming a dot.*

### 6.4 Collapse motion

- **Width:** `200ms cubic-bezier(0.23, 1, 0.32, 1)`, the strong ease-out used by `collapsible-sidebar`. It responds on the first frame instead of lagging behind the click. Test: at frame 1 (`16ms`) the width has moved ≥20%. The video's first-frame progress of about 22% is consistent with this curve.
- **Never use ease-in-out for the width.** It idles first, then rushes.
- **Closing:** labels start fading with the width and are fully faded by `150ms`, before the width lands at `200ms`.
- **Opening:** the width animates at once, and labels fade in over `150ms` starting with the width.
- **Collapse button:** anchored to the header's right edge (section 3), so it travels from `W - spine` to the spine with the width. Never re-center it in the rail with flex or margins.
- **Brand in the header:** fade the monogram and brand label out over `150ms` on collapse, because the button lands where the monogram sits.
- Reduced motion: follow section 4 (`transition: none`).

### 6.5 Collapse checklist

- [ ] Collapsed width equals `h + 2P` for the current `--sb-row` (`44`, `48`, or `56`).
- [ ] Every icon, the monogram, and the footer avatar stay on the spine while collapsing and when collapsed.
- [ ] The collapse button ends centered on the spine.
- [ ] Collapsed rows are `h × h` squares centered on their icons.
- [ ] Rows do not move vertically; section headings fade but keep their height.
- [ ] Labels fade in place with no slide, and are clipped rather than wrapped.
- [ ] Counts become a dot on the icon when collapsed.
- [ ] Width animates `200ms cubic-bezier(0.23, 1, 0.32, 1)` and has moved ≥20% at `16ms`; labels are fully faded by `150ms` on close and fade in over `150ms` from the start of opening.
- [ ] Focus rings and tooltips on the collapsed rail are not clipped.
