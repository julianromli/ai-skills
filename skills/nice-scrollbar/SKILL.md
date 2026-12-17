---
name: nice-scrollbar
description: >-
  Build or retrofit thin, quiet overlay custom scrollbars that follow the OS
  setting (always with a mouse, while scrolling on a trackpad), thicken with a
  track near the edge, darken while dragged, cap thumb length in menus, keep a
  sticky horizontal bar for wide tables, and optionally mark search matches,
  landmarks, or a position bubble on the track. Use for any custom, thin,
  minimal, macOS-like or 'nice' scrollbar, heavy grey native scrollbars, or
  scrollbars in sidebars, chat views, menus, popovers, dialogs, tables, or code
  blocks.
---
# Nice Scrollbar

Thin, quiet overlay scrollbars drawn on top of native scrolling, plus optional navigation marks on the track.

Source: [@kubai087, "999 Design Tips 032 · 滚动条的 6 个设计细节"](https://x.com/kubai087/status/2133364050474016893) and the author's follow-up reply with the full build prompt ([@kubai087 reply](https://x.com/Kubai087/status/2133379998174388678)). The 87 s video shows a Before/After demo of an AI chat app ("Wren") with six chapters: Thin and quiet, Capped length, Sticky bar, Search marks, Turn ticks, Position bubble.

**Where values come from.** Every number below is from the author's prompt, which says they "come from a working demo and [are] a default, not a requirement". Treat them as defaults: keep them unless the product's own tokens or the user say otherwise. Anything marked *(own default)* is not in the source.

## 1. Scope decision tree

Which scroll areas does the user want changed?
├── User named specific areas → change only those.
└── Not specified → list every scroll area (page, sidebars, lists, chat/document views, tables and other wide content, menus, selects, popovers, dialogs, code blocks, text areas) with one row each: where, what shows now (system "Always" and "When scrolling"), what is wrong, which of sections 3–9 apply. Ask which areas and which parts to change. Change only what is approved.

Which parts?
├── Any changed area → sections 3 (the bar), 4 (follow the system), 10 (a11y/platforms), 11 (build), 13 (checks).
├── Small containers (menus, selects, popovers, short panels) → section 5 (cap thumb length, menu lane).
├── Wide content with its own horizontal scroll inside a vertical scroll area → section 6 (sticky bar).
├── Area with in-page search → section 7 (search marks), only if asked.
├── Long structured view (chat turns, document headings, feed days) → section 8 (landmarks), only if asked.
└── Long list grouped by date, letter, or category → section 9 (position bubble), only if asked.

Related skills: `scrollbar-gutter` handles layout shift from classic scrollbars by reserving space; this skill removes the width instead by overlaying the bar. Do not add `scrollbar-gutter` to an area that uses this overlay bar. For sidebar scroll areas, keep `sidebar-polish` alignment (the nav scroll area uses `overflow-x: clip; overflow-y: auto`); the overlay bar must not move rows off their alignment.

## 2. Ground rules

- **Keep native scrolling.** Wheel, trackpad momentum, keyboard, touch, scroll anchoring, and find-in-page must keep working. Never reimplement scrolling with transforms. This is not list virtualisation.
- **Hide only the native bar, draw your own on top.** Styling `::-webkit-scrollbar` gives a bar that takes layout width on macOS whatever the setting, which is the problem being fixed.
- **Build once** as a shared scroll area component, then use it in the approved places.
- **No new dependency or scroll library** unless asked. Use the product's components, colours, and conventions.
- **Diagnose first, change only what is approved.**

## 3. The bar

Hide the native bar on the scrolling element:

```css
.scroll-area {
  scrollbar-width: none;            /* Firefox, modern Chrome/Safari */
}
.scroll-area::-webkit-scrollbar {   /* older WebKit/Blink */
  display: none;
}
```

Draw the custom bar in a wrapper that is positioned (`position: relative`) around the scrolling element, **outside** the scrolling content so it does not scroll away:

- **Hit zone:** 16px deep along the edge, holding a track and a thumb. The bar takes no layout width.
- **Thumb at rest:** 4px wide, 3px from the edge, 3px from each end of the track, fully rounded (`border-radius: 999px`), ink at 40%.
- **Pointer over the hit zone:** thumb 8px wide at 50%, over an 8px track at 6%.
- **While dragged:** thumb at 60%.
- **Width and colour change** over 150ms. *(own default)* ease-out, e.g. `cubic-bezier(0.23, 1, 0.32, 1)`; the source gives no curve.
- **Thumb length:** share of content in view × track length, at least 32px.
  `len = max(32, track × clientHeight / scrollHeight)`
- **Thumb position** follows the scroll position every frame.
- **Length changes** caused by content or rule changes ease: `len += (target - len) × (1 - e^(-14·dt))`. Scrolling only moves the thumb; it does not ease its length.
- **Dragging the thumb** scrolls in proportion.
- **Clicking the track** pages by 90% of the view, eased over about 260ms.
- **Semantics:** the bar is `aria-hidden="true"` and not focusable. The scrolling element itself stays the focusable, scrollable element (`tabindex="0"` on a non-focusable container that scrolls, so keyboard users can scroll it).
- **Keep content clear of the hit zone:** give the content right padding of at least 16px, otherwise anything at that edge cannot be clicked or selected.

```html
<div class="scroll-wrap">
  <div class="scroll-area">…content…</div>
  <div class="sb" aria-hidden="true">
    <div class="sb-track"></div>
    <div class="sb-thumb"></div>
  </div>
</div>
```

```css
.scroll-wrap { position: relative; }
.scroll-area { overflow: auto; scrollbar-width: none; padding-inline-end: 16px; }
.scroll-area::-webkit-scrollbar { display: none; }

.sb {
  position: absolute;
  inset-block: 0;
  inset-inline-end: 0;
  width: 16px;                 /* hit zone */
  --sb-ink: 0 0 0;             /* dark surfaces: 255 255 255 */
  touch-action: none;          /* (own default) thumb drags must not scroll the page on touch */
}
.sb-track,
.sb-thumb {
  position: absolute;
  inset-inline-end: 3px;
  border-radius: 999px;
  transition: width 150ms ease-out, background-color 150ms ease-out;
}
.sb-track { width: 8px; inset-block: 0; background: rgb(var(--sb-ink) / 0); }
.sb-thumb {
  width: 4px;
  background: rgb(var(--sb-ink) / 0.4);
  /* top and height are written by the rAF loop */
}
.sb:hover .sb-thumb,
.sb[data-near] .sb-thumb { width: 8px; background: rgb(var(--sb-ink) / 0.5); }
.sb:hover .sb-track,
.sb[data-near] .sb-track { background: rgb(var(--sb-ink) / 0.06); }
.sb[data-dragging] .sb-thumb { background: rgb(var(--sb-ink) / 0.6); }
```

The thumb stays 3px from each end of the track, so it travels inside `track - 6px`.

**Horizontal bars** use the same values rotated: hit zone 16px tall along the bottom, thumb 4px tall, 3px from the bottom edge.

## 4. Follow the system setting

macOS: with a mouse the bars are always shown; with a trackpad they appear only while scrolling. Follow what the browser does, do not guess by platform.

**Measure** with a hidden probe:

```js
function classicScrollbars() {
  const p = document.createElement("div");
  p.style.cssText = "position:absolute;top:-9999px;width:100px;height:100px;overflow:scroll;";
  document.body.appendChild(p);
  const classic = p.offsetWidth - p.clientWidth > 0;
  p.remove();
  return classic;
}
```

Measure again on resize and when the window regains focus (`focus` / `visibilitychange`), because plugging in a mouse or changing the OS setting changes the result.

- **Classic bars ("Always"):** the custom bar stays shown.
- **Overlay bars ("When scrolling"):**
  - Hidden at rest (`opacity: 0`), but still taking pointer events so hovering the edge reveals it.
  - Shown while the scroll position changes (whoever changed it: wheel, keyboard, programmatic), while the pointer is over the hit zone, and while dragging.
  - Fades out 800ms after the last of these, over 200ms.
  - Thumb at 30% in this mode.
- **Platform notes from the source:** macOS "Automatically based on mouse or trackpad" reports one or the other depending on the device, so the measurement covers it. Most Windows browsers report classic bars, so the thin bar stays shown. On Linux it depends on desktop and browser (GNOME overlay bars are followed by Firefox but usually not Chrome). Phones and tablets report overlay bars; see Touch in section 10.

```css
.sb { transition: opacity 200ms ease-out; }
.sb[data-mode="overlay"] { opacity: 0; }
.sb[data-mode="overlay"][data-visible] { opacity: 1; }
.sb[data-mode="overlay"] .sb-thumb { background: rgb(var(--sb-ink) / 0.3); }
.sb[data-mode="overlay"][data-visible]:hover .sb-thumb { background: rgb(var(--sb-ink) / 0.5); }
.sb[data-mode="overlay"][data-dragging] .sb-thumb { background: rgb(var(--sb-ink) / 0.6); }
```

## 5. Cap the thumb length, and menus

- When content is only a little taller than the view, the thumb fills most of the track and reads as a heavy block. **Cap thumb length at 40% of the track**; the floor stays 32px.
  `len = clamp(32, track × clientHeight / scrollHeight, 0.4 × track)`
- With a capped thumb, map scroll progress onto the remaining travel: `top = 3 + progress × (track - 6 - len)`.
- **Inside a menu or popover:** give the list a 10px lane on the bar's side (`padding-inline-end: 10px`) and put the thumb in the middle of that lane, 6px from the row highlight and 6px from the menu's edge, so the thumb never sits on a row's highlight. Here the 10px lane replaces the 16px content padding from section 3.

## 6. Sticky bar for wide content

A table or wide block with its own horizontal scroll keeps its horizontal bar at its own bottom, out of view while the block is taller than the view.

- Wrap the wide block; put its horizontal bar as `position: sticky; bottom: 2px;` inside the vertical scroll area, so it stays at the bottom of the view while any of the block is in view.
- **While stuck over content:** draw the thumb solid and light, an opaque light grey (`#d6d6d6` on white) with a 2px ring of the surface colour, so text does not show through.
- Back to the normal thumb when pointed at, dragged, or no longer stuck.

## 7. Search matches on the track

With in-page search open, mark every match on the vertical track at its position.

- Mark: 12 × 4px, fully rounded, highlight colour, 1px from the edge. Current match in the stronger highlight colour. 16px wide on hover. Hit area 5px around it.
- **Hover card** beside the track: the words around the match (about 30 characters before and 44 after, cut at word boundaries, with `…` where cut), the match highlighted, and a small tag for where it is when that helps (e.g. "Table header"). No counters or "Match 3 of 6" line.
- **Click:** scroll that match to 35% of the view over about 420ms and make it current in the search bar.

## 8. Landmarks on the track

For long views with structure (chat turns, document headings, feed days).

- One tick per landmark: 8 × 3px, 14px from the edge, ink at 22%. The one being read (the last landmark above 30% of the view) at 55%.
- Hidden at rest. Shown when the pointer is over the hit zone or the thumb is dragged, fading in over 180ms, 30ms apart from the top.
- Ticks near the pointer grow like a dock: width `6 + 20 × k^1.6` px, where `k = max(0, 1 - |pointerY - tickY| / 100)`.
- **Hover card:** for a chat turn, the question and the start of the answer (whole sentences, at least 40 characters, two lines at most), plus a tag for what the answer holds (e.g. "Table with 17 rows"); for a heading, its title and first line. No numbering.
- **Click:** scroll the landmark to 24px from the top.

## 9. Position bubble for long grouped lists

While the thumb of a long list grouped by date, letter, or category is dragged, show the group of the row beside the thumb's centre in a small dark pill beside the thumb: 15px semibold, "9 x 14px padding" (the source does not say which axis is which; the demo pill is wider than tall, so 9px block × 14px inline is the likely reading), vertically centred on the thumb. It follows the thumb and fades over 140ms when the drag ends.

## 10. Cards, colour, platforms, accessibility

- **Hover cards:** 330px wide, 16px padding, 18px radius, white with a 1px hairline and a soft shadow, placed 44px from the edge, centred on their mark and kept inside the view. They show at once; moving from one mark to the next replaces the content.
- **Colours:** ink at the opacities above on light surfaces; on dark surfaces, light ink at the same opacities (`--sb-ink: 255 255 255`). Match and landmark colours come from the product's tokens.
- **Windows high contrast (`forced-colors: active`):** give the scrolling element its native bar back (`scrollbar-width: auto`, and undo `::-webkit-scrollbar { display: none }`) and hide the custom one.
- **Touch:** no hover, so pointer rules do not apply. Show the thumb only while scrolling, make it draggable with a larger hit area, or keep the native bar; drop hover cards.
- **Never hide the scrollbar entirely on desktop:** in overlay mode it still appears while scrolling or when the pointer is near the edge, so users can see that content scrolls and where they are.
- **Reduced motion (`prefers-reduced-motion: reduce`):** no fades or easing on the thumb, marks, and ticks; show and hide at once, and jump instead of easing track paging and match/landmark scrolling.
- **Keyboard:** the custom bar is not a tab stop; keyboard scrolling happens on the scroll container, and overlay-mode bars must show while keyboard scrolling changes the position. Keep focus rings on content near the edge visible (do not clip them with the wrapper).
- **Screen readers:** the custom bar, marks, ticks, and bubble are hidden (`aria-hidden`); search results and landmarks stay reachable through the product's own search and navigation.

```css
@media (forced-colors: active) {
  .scroll-area { scrollbar-width: auto; }
  .scroll-area::-webkit-scrollbar { display: initial; }
  .sb { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .sb, .sb-track, .sb-thumb, .sb-tick, .sb-mark, .sb-bubble { transition: none; }
}
```

## 11. Build

- **Web:** one `requestAnimationFrame` loop for all visible scroll areas, reading `scrollTop` and sizes and writing transforms; `ResizeObserver` for size changes; stop the loop when nothing is shown or moving. Use pointer capture (`setPointerCapture`) for thumb dragging so the drag survives leaving the 16px zone.
- **Native apps:** use the platform's own scroll indicators and system setting (`NSScroller` preferred style on macOS, `UIScrollView` indicators on iOS, Android fading scrollbars); adapt sections 5–9 as overlays on them.

## 12. Pitfalls

- Styling `::-webkit-scrollbar` instead of overlaying: the bar takes width on macOS even in overlay mode.
- Putting the bar inside the scrolling content: it scrolls away.
- Content under the 16px hit zone: buttons, links, or text at the right edge become unclickable or unselectable.
- Menu thumb drawn over the row highlight: missing the 10px lane.
- RTL layouts: mirror the bar to the inline-end edge (logical insets, used in the CSS above).
- Guessing overlay vs classic by user agent instead of measuring.
- Overlay-mode bar with `pointer-events: none` while hidden: hovering the edge can no longer reveal it.
- Hiding the native bar without drawing a replacement: users lose the cue that content scrolls.
- Custom bar focusable or exposed to screen readers: duplicate, confusing controls.
- Easing the thumb position while scrolling: the thumb lags behind the content.
- `#d6d6d6` sticky thumb with no surface ring: text shows through or the thumb blends into content.
- Adding `scrollbar-gutter: stable` next to the overlay bar: reserves a strip for a bar that no longer takes space.

## 13. Check

- [ ] System set to Always and to When scrolling (and on Windows): no area loses width, bars show and hide as the setting says, nothing under the hit zone is lost.
- [ ] Rest thumb 4px, 3px from edge and ends; hover 8px with 8px track; dragged darker; 150ms width/colour change.
- [ ] A view barely taller than its content: thumb at most 40% of the track, never under 32px.
- [ ] Menu: thumb centred in the 10px lane, clear of row highlights and the menu edge.
- [ ] Wide table taller than the view: its horizontal bar is reachable without scrolling to the bottom; while stuck, text stays readable.
- [ ] Search marks, landmarks, and bubble land where they point.
- [ ] Dark mode, reduced motion, high contrast, touch, and keyboard scrolling checked.

## Credit

Based on [@kubai087 — 999 Design Tips 032 · 滚动条的 6 个设计细节](https://x.com/kubai087/status/2133364050474016893) and [the author's prompt reply](https://x.com/Kubai087/status/2133379998174388678).
