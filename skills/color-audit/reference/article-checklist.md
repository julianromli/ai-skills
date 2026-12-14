# Isaac's "Color for Designers": every point, how color-audit tests it, how to fix it

Source: https://x.com/isaacdsign/status/2130374365435060500 (article "Color for Designers", Dec 2026). Thresholds marked (h) are heuristics of this skill, not the article's.

| # | Article point (his words, short) | Check | Fix recipe |
| --- | --- | --- | --- |
| 1 | Mute most of your colors; bright only where attention is needed, like the main button | MUTE: vivid (C ≥ 0.14) pixel share (h: 15% LOW, 25% MEDIUM); vivid on clickable vs decoration | lower chroma of big surfaces, same hue; keep full chroma for the primary action |
| 2 | Greyscale test: can you still tell what is important? | GREY: grey render, CTA luminance ratio (h: ≥ 3:1), hues at same grey (h: ΔL < 0.05), tonal range (h: < 0.30) | change lightness, not hue; contrast carries hierarchy, color decorates it |
| 3 | One brand color, lots of neutrals | BRAND: hue families ≥ 10% of saturated pixels or ≥ 2 filled/text elements, status contexts excluded (h: ≥ 3 flags) | recolor extras to neutral or tie to a status role |
| 4 | 60-30-10 (dominant, usually neutral; secondary; accent) | PROP via OKLab k-means (h: dominant 45–85%, accent ≤ 25%) | a starting point when a design feels flat or busy, not a rule |
| 5 | Scale of 10 steps 50–900, pick a step, don't invent shades | SCALE: ramps in `--x-50…900` (even L, constant hue), colors not in tokens, ≥ 5 distinct shades of one hue, near-duplicate greys; fit to "brand over black/white at α" | `scale.py "#hex"`. Tip from the article: black frame under, brand frame on top, opacity 80/60/40% for darker steps (white underlay for lighter) |
| 6 | Name colors by their job (text-secondary, error), not grey-500 / red | NAMES: tokens classified role / primitive / appearance / opaque; components using primitives; literals beside tokens; appearance utilities | two tiers: `--blue-600` (value) → `--interactive` (role). Components use only the role tier |
| 7 | Red for errors, green for success; no decoration | STATUS: red/green elements outside error/success context; brand in a status hue | move to brand/neutral; if brand is red/green, always pair status with icon + text |
| 8 | One color for clickable things | CLICK: clickable hue reused on static text/icons/fills; > 2 clickable hues | decorative headings/icons: neutral or another step; one interactive hue |
| 9 | Design every state: default, hover, pressed, focused, disabled | STATES: live hover / mouse-down / Tab probe, computed-style diff; disabled vs enabled | one step lighter/darker on the scale per state; focus ring in a brand step |
| 10 | Don't flip colors for dark mode: dark greys not black, lighter surfaces for depth, less saturated brights | DARK: bg L (h: < 0.10 = pure black), card-like surfaces vs parent L, accent value light vs dark, neon text (C > 0.20 at L > 0.72) | bg L ≈ 0.15–0.25; each elevation +0.03–0.06 L; accent chroma ×0.8, a step lighter |
| 11 | Contrast: 4.5:1 body text | CONTRAST on rendered backgrounds, both modes; 3:1 for ≥ 24px or ≥ 18.66px bold | move L only (emil-color repair rule) |
| 12 | Don't rely on color alone: icon or message; label charts | COLORONLY: error without message/icon; selected = color only; links without underline; red/green numbers; unlabeled charts | add icon + text; weight/underline/indicator; ▲▼ and +/−; direct labels |
| 13 | Some colors are lighter than they look; trust your eyes | LIGHTNESS: equal HSL L vs OKLab L gap > 0.12; sheet shows both orderings | match perceived L for same-role colors, confirm by eye |
| 14 | Tint your greys toward the brand (warm with warm, cool with cool) | TINTGREY: neutrals with chroma < 0.004 beside brand chroma ≥ 0.08 | same L, chroma ≈ 0.01, brand hue |
| 15 | Judge colors in place, not as swatches | INPLACE: brand vs each surface (h: ≥ 3:1), declared vs rendered; crops on the sheet | adjust per surface, or add a border/shadow |
| 16 | Tint your shadows | TINTSHADOW: neutral shadows beside brand/tinted surfaces | same alpha, color = dark brand/surface hue (`oklch(0.25 0.05 H / a)`) |
