---
name: scrollbar-gutter
description: >-
  Prevent 12-15px horizontal layout shift when classic scrollbars appear or
  disappear (overflowing lists/tables with right-aligned values, and
  modal/drawer scroll-lock on html) using scrollbar-gutter: stable with cross-OS
  and scroll-lock library guardrails.
---
# Scrollbar Gutter

Prevent horizontal layout shift when a classic scrollbar appears or disappears (typically 12–15px on Windows and macOS "Always" scrollbar mode). Reserve the gutter up front with `scrollbar-gutter: stable` instead of letting content jump sideways.

## Decision Tree

What is shifting horizontally?
├── A scrollable container (list, table, queue, feed, sidebar, popover)
│   └── Put `scrollbar-gutter: stable;` on that scroll container (the element with `overflow-y: auto`).
│       Do not put it on `html` just to fix an inner container.
├── The whole page when a modal, dialog, drawer, or sheet locks body scroll
│   └── Does the document (`html`) actually scroll?
│       ├── Yes → Put `scrollbar-gutter: stable;` on `html`.
│       └── No (fixed-viewport app shell with `h-screen overflow-hidden`)
│           └── Do not put it on `html` (it creates a dead strip on classic scrollbars).
│               Put it only on the inner panels that scroll.
└── Centered narrow content that looks visibly off-center with a right-only gutter
    └── Use `scrollbar-gutter: stable both-edges;` on that container only.
        Never use `both-edges` on data tables, dense lists, or sidebars (it wastes left-edge space).

## Exact Recipes

### 1. Scrollable list, table, or live queue
When live rows or dynamic items push a box past its max-height, a classic scrollbar steals 12–15px of inner width and shifts right-aligned numbers, timestamps, badges, and chevrons to the left.

```css
.scroll-list {
  overflow-y: auto;
  scrollbar-gutter: stable;
}
```

Tailwind CSS (v4 or arbitrary property):

```html
<div class="overflow-y-auto [scrollbar-gutter:stable]">
  <!-- rows with right-aligned amounts / chevrons -->
</div>
```

### 2. Page-level modal / drawer scroll lock
When a modal locks scroll on `body`/`html`, the viewport scrollbar disappears and the entire page shifts right by the scrollbar width. Reserving the gutter on `html` keeps the page locked at `0px` shift.

```css
html {
  scrollbar-gutter: stable;
}
```

## Guardrails

1. **Never double-compensate with JS scroll-lock libraries.** Libraries like Radix UI (`react-remove-scroll`), Headless UI, and MUI inject `padding-right` / `margin-right` on `body` when a dialog opens. If `html` already has `scrollbar-gutter: stable`, inspect the computed `body` styles while a modal is open — if the library still adds right padding, disable its scrollbar compensation or pick one mechanism, never both.
2. **Watch non-scrolling pages.** `html { scrollbar-gutter: stable; }` leaves an empty strip on the right even on short pages that do not scroll (on classic scrollbars). If an app uses a locked viewport shell (`height: 100dvh; overflow: hidden`) and scrolls inside panes, omit `scrollbar-gutter` on `html` and apply it only to the scrolling panes.
3. **Require a scroll container.** `scrollbar-gutter: stable` reserves space only on elements whose overflow can scroll (`overflow-y: auto` or `scroll`, or the root `html` viewport). Putting it on an element with `overflow: visible` or `overflow: hidden` has no effect.
4. **Keep `position: fixed` headers aligned.** Full-width `position: fixed` or `sticky` bars inside a page with `html { scrollbar-gutter: stable; }` must span `width: 100%` (not `100vw`), because `100vw` includes the reserved gutter and causes horizontal overflow or misalignment.

## Verification (Mandatory)

macOS defaults to overlay scrollbars, which hide both the layout jump and the reserved gutter. Never sign off after testing only with macOS overlay scrollbars.

- [ ] Enable classic scrollbars (macOS: System Settings → Appearance → Show scroll bars → **Always**, or test on Windows / Linux desktop Chrome).
- [ ] **Containers:** Add or expand items until the container crosses its overflow threshold; right-aligned numbers, icons, and chevrons must move `0px`.
- [ ] **Modals/drawers:** Open and close a scroll-locking modal on a scrollable page; the page content and header must move `0px`, and no double gap may appear on the right.
- [ ] **Short pages:** Check a non-scrolling page or fixed-viewport shell to confirm no unwanted dead strip appears.

## Sources

- [@uiwithjay](https://x.com/uiwithjay/status/2127642891355042162) — `scrollbar-gutter: stable` on overflowing lists/tables so right-aligned numbers do not jump.
- [@nexvyn](https://x.com/nexvyn/status/2127648003834187987) — `html { scrollbar-gutter: stable; }` so modal scroll-lock does not jump the whole page.
