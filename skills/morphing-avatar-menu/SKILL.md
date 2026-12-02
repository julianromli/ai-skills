---
name: morphing-avatar-menu
description: >-
  Build a morphing avatar-to-menu component in React + Motion where a circular
  avatar expands into an account menu card using dual layoutId ("card" and
  "avatar"), one shared spring, 180ms delayed content fade-in, and 120ms
  content-first exit. Use when implementing or reviewing a morphing
  profile/avatar dropdown or shared-layout button-to-menu transition.
---
# Morphing Avatar Menu

Turn a circular avatar trigger into an expanded account menu as one continuous physical object instead of a detached popover. Adapted from `@Nil_phy_dreamer`'s Motion pattern and held to Emil Kowalski's motion and accessibility rules.

## When to Use (and When to Skip)

```
Is this an occasional account/profile menu (clicked a few times per session)?
├── No (command palette, power-tool menu opened 100+ times/day, or keyboard-shortcut triggered)
│   └── Skip the morph. Open instantly or use a 150ms scale(0.96) + opacity popover.
└── Yes
    └── Does the project already use Motion (`motion/react` or `framer-motion`)?
        ├── Yes → Use the dual `layoutId` recipe below.
        └── No → Never install Motion just for one menu. Use a CSS `clip-path` + opacity popover instead.
```

## Core Architecture: Two Shared Elements, One Spring

Never morph the text or menu rows. Morph only the outer surface and carry the avatar image across it.

1. **Outer surface (`layoutId="${id}-card"`)**: The closed avatar button wrapper and the open menu card share one `layoutId`. Motion projects it as one box growing from the circle into the card.
2. **Avatar image (`layoutId="${id}-avatar"`)**: The circular photo gets its own `layoutId` inside both states. It never stretches into a rectangle; it stays a circle and glides to its resting spot in the open header (top-right when anchored right).
3. **Unique IDs per instance**: Always prefix both `layoutId` values with React's `useId()` (or wrap in `<LayoutGroup>`). Colliding `layoutId`s across two menus on the same page will fly an avatar across the screen.

## Exact Timing & Choreography

| Element | Role | Open | Close | Why |
| --- | --- | --- | --- | --- |
| Card surface (`layoutId="card"`) | Lead | Spring: `duration: 0.5, bounce: 0.25` (or `bounce: 0` for quiet/enterprise UI) | Same spring, starts after content clears (or immediately with fast 120ms exit) | Shared spring keeps card and avatar moving as one object. |
| Avatar (`layoutId="avatar"`) | Lead (paired) | Identical spring to card | Identical spring to card | Paired elements must share timing; mismatched springs look detached. |
| Menu content (header text + rows) | Support | Opacity `0 → 1`, `delay: 0.18`, `duration: 0.2`, `ease: "easeOut"` | Opacity `1 → 0`, `duration: 0.12`, `ease: "easeIn"` | Text inside a box that is still narrow looks squashed and clipped. Waiting 180ms lets the box reach near-full width first; exiting in 120ms clears text before the box collapses. |
| Individual menu rows | Static | No stagger, no slide, no blur | Exit together with the group | One entrance per container. Staggering menu rows slows every repeat open. |

### Bounce Decision

- **Expressive / consumer / showcase UI**: `{ type: "spring", duration: 0.5, bounce: 0.25 }`
- **Dense product / B2B / frequent UI**: `{ type: "spring", duration: 0.35, bounce: 0 }`

## Non-Negotiable Implementation Rules

1. **Inline `borderRadius` on the card**: Always pass `style={{ borderRadius: isOpen ? 20 : 9999 }}` (or your card radius) as an inline style prop, never only as a Tailwind class. Motion's FLIP scale-correction only reads inline `borderRadius`; without it, corners warp oval mid-morph.
2. **Inline `borderRadius: 9999` on the avatar**: Same reason — keeps the photo a true circle during scale projection.
3. **Lock inner content width**: Give the inner content wrapper a fixed width (e.g. `w-[260px]`) matching the open card and put `overflow-hidden` on the morphing card. Without a locked width, text reflows line-by-line while the box resizes.
4. **Anchor the card to the trigger corner**: Render a `relative` anchor container sized to the closed avatar, and position the open card `absolute right-0 top-0` (for a top-right header avatar) or `left-0 top-0` (for top-left). The card then expands away from the screen edge instead of jumping from center.
5. **No initial page-load animation**: Set `initial={false}` on `<AnimatePresence>`. The resting avatar must never animate on first paint.
6. **Interruptible close sequence**: If you delay the card collapse by 80–120ms so text clears first ("text first, then the box"), store the timeout in a ref and clear it on re-open or unmount. Clicking mid-close must immediately reverse to open without flickering or stranding two mounted cards.
7. **Reduced motion — always**: Gate with `useReducedMotion()`. When reduced motion is enabled, set `transition={{ duration: 0 }}` on both shared elements and skip the 180ms content delay so the menu swaps instantly.

## Reference Skeleton (React + Motion)

```tsx
import { useEffect, useId, useRef, useState } from "react";
import { AnimatePresence, LayoutGroup, motion, useReducedMotion } from "motion/react";

const CARD_WIDTH = 260;

export function MorphingAvatarMenu({ user, items }: Props) {
  const id = useId();
  const reduced = useReducedMotion();
  const [phase, setPhase] = useState<"closed" | "open" | "closing">("closed");
  const closeTimer = useRef<number | null>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const isExpanded = phase !== "closed";
  const showContent = phase === "open";

  const spring = reduced
    ? { duration: 0 }
    : { type: "spring" as const, duration: 0.5, bounce: 0.25 };

  function openMenu() {
    if (closeTimer.current) {
      window.clearTimeout(closeTimer.current);
      closeTimer.current = null;
    }
    setPhase("open");
  }

  function closeMenu(returnFocus = false) {
    if (phase === "closed") return;
    if (reduced) {
      setPhase("closed");
      if (returnFocus) requestAnimationFrame(() => triggerRef.current?.focus());
      return;
    }
    setPhase("closing");
    closeTimer.current = window.setTimeout(() => {
      closeTimer.current = null;
      setPhase("closed");
      if (returnFocus) requestAnimationFrame(() => triggerRef.current?.focus());
    }, 100); // lets 120ms text exit nearly finish before box collapses
  }

  useEffect(() => {
    if (!isExpanded) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") closeMenu(true);
    };
    const onPointerDown = (e: PointerEvent) => {
      if (!containerRef.current?.contains(e.target as Node)) closeMenu(false);
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("pointerdown", onPointerDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("pointerdown", onPointerDown);
    };
  }, [isExpanded]);

  useEffect(() => () => {
    if (closeTimer.current) window.clearTimeout(closeTimer.current);
  }, []);

  return (
    <LayoutGroup id={id}>
      <div ref={containerRef} className="relative size-10">
        {!isExpanded ? (
          <motion.button
            ref={triggerRef}
            type="button"
            layoutId={`${id}-card`}
            transition={spring}
            style={{ borderRadius: 9999 }}
            onClick={openMenu}
            aria-haspopup="menu"
            aria-expanded={false}
            aria-label={`Open account menu for ${user.name}`}
            className="relative grid size-10 place-items-center overflow-hidden bg-neutral-900 focus-visible:outline-2 focus-visible:outline-offset-2"
          >
            <motion.img
              layoutId={`${id}-avatar`}
              transition={spring}
              style={{ borderRadius: 9999 }}
              src={user.avatarUrl}
              alt=""
              className="size-10 object-cover"
            />
          </motion.button>
        ) : (
          <motion.div
            layoutId={`${id}-card`}
            transition={spring}
            style={{ borderRadius: 20, width: CARD_WIDTH }}
            role="menu"
            className="absolute right-0 top-0 z-50 overflow-hidden bg-neutral-900 p-4 shadow-xl"
          >
            {/* Avatar anchored top-right, carried by the same spring */}
            <div className="flex items-start justify-between gap-3">
              <AnimatePresence initial={false}>
                {showContent && (
                  <motion.div
                    key="header-text"
                    initial={reduced ? { opacity: 1 } : { opacity: 0 }}
                    animate={{ opacity: 1, transition: reduced ? { duration: 0 } : { delay: 0.18, duration: 0.2, ease: "easeOut" } }}
                    exit={{ opacity: 0, transition: reduced ? { duration: 0 } : { duration: 0.12, ease: "easeIn" } }}
                    className="min-w-0"
                  >
                    <p className="truncate text-sm font-semibold text-white">{user.name}</p>
                    <p className="truncate text-xs text-neutral-400">{user.email}</p>
                  </motion.div>
                )}
              </AnimatePresence>

              <button
                type="button"
                onClick={() => closeMenu(true)}
                aria-label="Close account menu"
                className="shrink-0 rounded-full focus-visible:outline-2 focus-visible:outline-offset-2"
              >
                <motion.img
                  layoutId={`${id}-avatar`}
                  transition={spring}
                  style={{ borderRadius: 9999 }}
                  src={user.avatarUrl}
                  alt=""
                  className="size-10 object-cover"
                />
              </button>
            </div>

            <AnimatePresence initial={false}>
              {showContent && (
                <motion.div
                  key="menu-body"
                  initial={reduced ? { opacity: 1 } : { opacity: 0 }}
                  animate={{ opacity: 1, transition: reduced ? { duration: 0 } : { delay: 0.18, duration: 0.2, ease: "easeOut" } }}
                  exit={{ opacity: 0, transition: reduced ? { duration: 0 } : { duration: 0.12, ease: "easeIn" } }}
                  className="mt-3 flex flex-col gap-1"
                  style={{ width: CARD_WIDTH - 32 }}
                >
                  {items.map((item) => (
                    <button
                      key={item.id}
                      role="menuitem"
                      type="button"
                      onClick={() => { item.onSelect(); closeMenu(false); }}
                      className="flex h-10 w-full items-center gap-3 rounded-lg px-2.5 text-left text-sm text-white hover:bg-white/10"
                    >
                      {item.icon}
                      <span className="flex-1 truncate">{item.label}</span>
                      {item.trailing}
                    </button>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        )}
      </div>
    </LayoutGroup>
  );
}
```

## Accessibility & Polish Checklist

- [ ] Avatar trigger has a minimum 40–44px hit target (use invisible padding if the visual circle is 32–36px).
- [ ] `Escape` closes the menu and returns focus to the avatar button.
- [ ] Clicking outside closes the menu without trapping focus.
- [ ] `prefers-reduced-motion: reduce` collapses all springs and delays to `0`.
- [ ] Tested rapid click-open → click-close → click-open mid-flight: no stuck state, no clipped/squashed text, no oval corner distortion.
- [ ] Long user names and emails truncate cleanly (`min-w-0` + `truncate`) without widening the card.
