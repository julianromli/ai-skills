---
name: color-audit
description: >-
  Audit how color is used on a rendered screen or codebase against Isaac's
  "Color for Designers" checklist. Takes a URL, local HTML file, screenshot or
  source folder and measures it (greyscale test, 60-30-10, brand + neutrals,
  50-900 scales, role names, red/green discipline, one clickable color,
  hover/pressed/focus/disabled states, dark mode, contrast, color-only signals,
  perceived lightness, tinted greys and shadows, colors judged in place), then
  reports findings by severity with an annotated sheet. Use when the user says
  audit the colors, check the color, review the palette, greyscale test,
  60-30-10, is my color usage good, does the dark mode look right, color review,
  color QA, or asks to review colors on a page, screenshot, PR or design before
  shipping. Report-only by default.
---
# Color audit

Checks a screen the way Isaac's "Color for Designers" article teaches it, but with numbers. Every point in the article's cheatsheet is a check below. The article is a method, not a law: 60-30-10 and "mute most colors" are heuristics, so they get LOW or MEDIUM, never HIGH.

Deeper detail lives in two sibling skills and this one stands without them: `better-colors` (token structure, ramps, contrast files) and `emil-color` (oklch values, repairing a failing pair by moving L). Use them to go deeper or to fix, not to run the audit.

## Setup (once, ~10 s)
```
bash <skill-dir>/scripts/setup.sh      # prints the venv python to use; needs Chrome or installs Playwright's Chromium
```
`<skill-dir>` is this skill's folder (the one containing this SKILL.md). Use that python for everything below. Needs `playwright numpy pillow`.

## Run
```
PY=$(bash <skill-dir>/scripts/setup.sh)
$PY <skill-dir>/scripts/audit_screen.py <https://url | page.html | shot.png> --out ./color-audit-out [--src ./repo] [--brand "#hex"] [--no-dark] [--no-states] [--width 1440]
```
It writes `report.md`, `findings.json`, `sheet.png`, `light.png`, `dark.png`, `grey.png` and prints the counts. A URL or HTML file runs everything: Playwright loads it in light, then dark (via `prefers-color-scheme`, falling back to a `.dark` / `data-theme` toggle), reads the DOM and CSS, hovers, presses and Tabs through a sample of real controls, and measures pixels. A screenshot runs the pixel checks only and lists the rest as Not verified. `--src` adds `scan_code.py` (token names, literals, black shadows, `outline: none`, hover-without-focus) with `path:line` locations.

Per-point thresholds, fix recipes and the article mapping: `reference/article-checklist.md`.

Other helpers: `scan_code.py <dir>` (code side only), `scale.py "#hex" [--css name] [--tint-neutrals]` (builds the 50-900 scale and tinted neutrals).

## Workflow
1. Run the audit. Do not reply from `report.md` alone: open `sheet.png`. Judge by eye what the numbers cannot: does the greyscale panel still show what matters, do the in-place crops look right, does the perceived-lightness strip match the brand.
2. Drop findings that are intentional (a hero mock, an illustration, a code window, third-party widgets). Say you dropped them and why. Never hide a HIGH to get an Approve.
3. If the target is a codebase you can edit, also read the tokens file and run the checks that need judgment (below, "Judgment checks").
4. Report. Offer small safe fixes (tinted shadow, hover step, underline, focus ring). Do not repaint unasked: a failing pair is reported with its measured ratio and the threshold, the color is a design decision.
5. After any fix, re-run and quote the before and after numbers.

## The checks (article point → what is measured → bar)
| Code | Article point | Measured | Flag when |
| --- | --- | --- | --- |
| MUTE | Mute most of your colors | share of pixels with OKLCH chroma ≥ 0.14, photos excluded; share of those on clickable elements | vivid ≥ 15% (MEDIUM ≥ 25%); or bright color is decoration, not attention |
| GREY | Do the greyscale test | greyscale render; luminance ratio of each filled button vs what surrounds it; hues at the same grey; tonal range | CTA < 3:1; different hues within ΔL 0.05; big colors span < 0.30 L |
| BRAND | One brand color, lots of neutrals | hue families in pixels and in filled/text elements (status contexts excluded) | ≥ 3 families (MEDIUM ≥ 4) |
| PROP | 60-30-10 | OKLab k-means: dominant / secondary / accent share | dominant < 45% or > 85%, accent > 25%. Heuristic, LOW |
| SCALE | A scale, no invented shades | `--hue-50…900` ramps (even L steps, one hue); distinct colors per hue vs declared tokens; near-duplicate greys; does an off-scale color equal brand over black/white at some opacity (the article's underlay tip) | ≥ 5 hand-picked shades of one hue and no scale; uneven ramp that the page uses |
| NAMES | Name colors by their job | token names (role / primitive / appearance / opaque), components using ramp steps directly, literals next to tokens, utility classes | `--blue-button`, `--c1`, no role tier, raw values everywhere |
| STATUS | Red errors, green success | red/green on elements not in an error/success context; brand hue colliding with a status hue | decorative red or green |
| CLICK | One color for clickable things | clickable hue (filled buttons, link color that is not the body text) reused on static text, icons, fills; number of clickable hues | static element within 15° of the clickable hue; ≥ 3 hues |
| STATES | Design every state | hover and pressed (mouse down) and keyboard focus (Tab) probed live on a sample, computed style diffed on the element and its children; disabled vs enabled | no visible change; focus invisible = HIGH; UA ring only = LOW |
| DARK | Not just flipped | dark page bg, elevation direction, accent softened, neon text, mirrored-looking theme | pure black, raised surfaces darker than parent, same accent value in both modes |
| CONTRAST | Check your contrast | every text pair on its rendered bg (sampled from pixels over images/gradients), both modes | < 4.5:1 (3:1 large text) |
| COLORONLY | Never color alone | red-bordered field without message/icon/aria-describedby; selected state differing only by color; links without underline; red/green numbers without sign or icon; unlabeled multi-color charts | any; error without message = HIGH |
| LIGHTNESS | Lighter than they look | pairs with equal HSL lightness but different OKLab L; sheet strip orders swatches both ways | ΔL > 0.12 at equal HSL L (LOW) |
| TINTGREY | Tint your greys | chroma of greys actually used vs the brand hue | ≥ 70% of grey usage chroma < 0.004 beside a brand with chroma ≥ 0.08 |
| INPLACE | Judge in place | brand color's contrast against every surface it renders on; declared vs rendered color; crops on the sheet | < 3:1 on a surface, or rendered ≠ declared |
| TINTSHADOW | Tint your shadows | box/text/drop shadow colors | pure black/grey shadow beside a brand or tinted surface |

## Judgment checks (do these yourself, the scripts only assist)
- **Scale step when you fix**: pick from `scale.py` output, never a new shade. The article's tip: brand color over a black frame at 80/60/40% for the darker steps, over white for the lighter ones. For evenly spaced steps use the oklch column.
- **Eyes over numbers** on perceived lightness: yellow and blue at the same lightness number do not look equally light.
- **Dark mode** is a separate design: dark greys (L ≈ 0.15–0.25), surfaces lighter as they rise, accents less saturated. Do not report "inverted" when the values are fine just because they mirror.
- **Greyscale hierarchy**: the script measures CTAs and tonal range. You decide if headings, selected tabs and errors still read in `grey.png`.

## Cheatsheet (the article's, each line is a check)
- One brand color, plenty of neutrals → BRAND, MUTE
- 60% dominant, 30% secondary, 10% accent → PROP
- Build a scale instead of inventing new shades → SCALE
- Name colors by their role, not their appearance → NAMES
- One color for everything clickable → CLICK (and STATUS for red/green)
- Check contrast on anything people read → CONTRAST
- Never rely on color alone → COLORONLY, GREY
- Judge colors in place, not as swatches → INPLACE, LIGHTNESS
- Plus the article's detail rules: every state → STATES; dark mode is not an inversion → DARK; tint greys → TINTGREY; tint shadows → TINTSHADOW

## Report format (same as better-colors)
Group under the article point each finding breaks, ordered by severity, one row per root cause with every location:

| Severity | Location | Before | After | Why |
| --- | --- | --- | --- | --- |

`HIGH` = unreadable, misleading status color, error shown by color alone, invisible focus. `MEDIUM` = noticeable system or theme failure. `LOW` = polish or heuristic. Location is a selector (plus text) for a rendered page or `path:line` for code. End with `Block` if any HIGH remains, else `Approve`. Never `Approve` what you did not inspect: list every check that did not run under `Not verified`. With nothing to report, write "No actionable color findings" and the verification line. Send `sheet.png` with the report.

## Limits to say out loud
- DOM, CSS and states need a URL or HTML file. A screenshot only gets pixel checks.
- Photos and `<video>`/`<canvas>` are excluded from area stats; canvas charts cannot be inspected.
- Cross-origin stylesheets can hide tokens and state rules; the report says how many were blocked.
- No dark variant found = dark checks are Not verified (unless the page is dark by default, then its default view is judged as the dark theme).
- Hover probes miss JS-only hover that needs real timing; a "no hover" finding on a Framer/animated site is a prompt to look, not a verdict.
- The brand/clickable color is detected (most common filled interactive color, links that merely use the body text color ignored). It can pick the wrong button. If the report names a brand color that is not the brand, re-run with `--brand "#hex"`.
- Auth-gated screens: ask for a screenshot or a logged-in HTML export; do not log in for the user.
