---
name: color-audit
description: >-
  Audit how color is used on a rendered screen or codebase against Isaac's
  "Color for Designers" checklist. Takes a URL, local HTML file, screenshot or
  source folder, captures pages with the agent-browser CLI and measures them
  (greyscale test, 60-30-10, brand + neutrals, 50-900 scales, role names,
  red/green discipline, one clickable color, hover/pressed/focus/disabled
  states, dark mode, contrast, color-only signals, perceived lightness, tinted
  greys and shadows, colors judged in place), then reports findings by severity
  with an annotated sheet. Use when the user says audit the colors, check the
  color, review the palette, greyscale test, 60-30-10, is my color usage good,
  does the dark mode look right, color review, color QA, or asks to review
  colors on a page, screenshot, PR or design before shipping. Report-only by
  default.
---
# Color audit

Checks a screen the way Isaac's "Color for Designers" article teaches it, but with numbers. Every point in the article's cheatsheet is a check below. The article is a method, not a law: 60-30-10 and "mute most colors" are heuristics, so they get LOW or MEDIUM, never HIGH.

Deeper detail lives in two sibling skills and this one stands without them: `better-colors` (token structure, ramps, contrast files) and `emil-color` (oklch values, repairing a failing pair by moving L). Use them to go deeper or to fix, not to run the audit.

## Setup (once, about 10 s)
Two things, both work on macOS and Linux:
1. The browser driver, Vercel's agent-browser CLI: `npm i -g agent-browser && agent-browser install` (Linux also needs `agent-browser install --with-deps`). Docs: https://agent-browser.dev, `agent-browser skills get core`.
2. The scorer's Python (3.9+, only Pillow and numpy, no browser library), in a venv outside the skill folder:
```
PY=$(bash <skill-dir>/scripts/setup.sh)      # creates ~/.cache/color-audit/venv, prints its python
```
Nothing in this skill imports Playwright.

## Run (the short way)
```
PY=$(bash <skill-dir>/scripts/setup.sh)
$PY <skill-dir>/scripts/audit_screen.py <https://url | page.html | shot.png | ./repo> --out ./color-audit-out [--src ./repo] [--brand "#hex"] [--no-dark] [--no-states] [--width 1440]
```
For a URL or HTML file this runs `scripts/capture.py` (which only issues agent-browser commands, listed below) into `--out` and then scores it. It writes `report.md`, `findings.json`, `sheet.png`, `light.png`, `dark.png`, `grey.png` and prints the counts. A screenshot runs the pixel checks only and lists the rest as Not verified. A source folder runs the code scan only. `--src` adds `scan_code.py` (token names, literals, black shadows, `outline: none`, hover-without-focus) with `path:line` locations.

## Capture with agent-browser (what capture.py runs; do these by hand when you need to look around or recover)
Use your own session name and the launch args on the first command, because launch args stick to the browser:
```
AB="agent-browser --session color-audit --args --blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4"
OUT=./color-audit-out; mkdir -p $OUT
# 1. light
$AB open <url>                              # a local file works as file:///abs/path/page.html
$AB set viewport 1440 900
$AB set media light                         # emulates prefers-color-scheme: light
$AB wait --load load; $AB wait --load networkidle --timeout 6000    # the second one may time out on busy SPAs: fine
# 2. wake lazy content, back to the top
$AB eval --stdin <<'EOF'
(async()=>{const H=document.documentElement.scrollHeight;for(let y=0;y<Math.min(H,7000);y+=Math.floor(innerHeight/2)){scrollTo(0,y);await new Promise(r=>setTimeout(r,90))}scrollTo(0,0);await new Promise(r=>setTimeout(r,500));return H})()
EOF
# 3. read the DOM + CSS (JSON comes back under data.result)
( echo "("; cat <skill-dir>/scripts/dom_probe.js; echo ")()" ) | $AB --json eval --stdin | $PY -c 'import sys,json;print(json.dumps(json.load(sys.stdin)["data"]["result"]))' > $OUT/light-dom.json
# 4. screenshot, whole page
$AB screenshot --full $OUT/light.png
# 5. dark: same page, same session
$AB set media dark                          # emulates prefers-color-scheme: dark, no reload needed
#    repeat 2-4, writing $OUT/dark-dom.json and $OUT/dark.png
```
**Dark mode method.** `set media dark` is the primary one (agent-browser sets the emulated media feature through CDP). If almost nothing changes (under 10% of elements change color), the site keys dark mode off a class or attribute, so `capture.py` also does `set media light`, runs `document.documentElement.classList.add('dark')` plus `data-theme='dark'` and `style.colorScheme='dark'` via `eval`, and saves `dark-class-dom.json` and `dark-class.png`. The scorer uses the media capture when it differs from light by pixels, else the class capture (reported as "class/data-theme toggle (simulated)"), else it treats a dark-by-default page as the dark theme.

**Hover, pressed, focus** (what `states.json` holds). `dom_probe.js` tags every element with `data-ca-id` and defines `window.__caSigTree(el)` (computed color, background, border, outline, shadow, decoration, opacity, transform, filter, weight of the element and its first 8 descendants). For about 10 sampled controls (buttons first, one per visual signature):
```
$AB eval --stdin <<< "…scrollIntoView({block:'center',behavior:'instant'}) of [data-ca-id=N], return its center x,y and whether it is the top element there…"
$AB mouse move 2 2                          # park the pointer elsewhere; eval __caSigTree → baseline
$AB mouse move <x> <y>                      # wait ~400 ms for transitions; eval __caSigTree → hover
$AB mouse down left                         # wait ~260 ms; eval __caSigTree → pressed
$AB mouse move 2 2; $AB mouse up left
$AB screenshot '[data-ca-id="N"]' $OUT/state-hover.png     # element screenshot (also state-press.png), first control only
# keyboard: reset focus, then Tab through the first 14 stops
$AB press Tab                               # eval: document.activeElement's data-ca-id and __caSigTree → focus
$AB screenshot $OUT/state-focus.png
$AB close
```
The scorer diffs the signatures, so an element with no visible change on hover, press or focus is a finding. Only `capture.py` writes `states.json` in the format the scorer reads; do not hand-write it, rerun `capture.py --no-dark` instead. Score a folder with `$PY <skill-dir>/scripts/audit_screen.py --capture $OUT --out $OUT`.

Why the launch args: headless Chrome reports `(hover: none)` and `(pointer: coarse)`, so Tailwind v4 style `hover:` rules (wrapped in `@media (hover: hover)`) never apply and every control looks like it has no hover state. The `--blink-settings` args make it report a mouse. Without them hover findings are false positives.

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
- agent-browser's headless Chrome identifies itself as HeadlessChrome. A site that serves a bot wall to it gives a wall to audit: check `light.png` first, and set `AGENT_BROWSER_USER_AGENT` if needed.
- Pages taller than 7000 px are scored on their top 7000 px (the rest is not looked at); very tall pages (over about 16000 px) may fail the full-page screenshot, then capture at a shorter viewport or screenshot a section.
- The brand/clickable color is detected (most common filled interactive color, links that merely use the body text color ignored). It can pick the wrong button. If the report names a brand color that is not the brand, re-run with `--brand "#hex"`.
- Auth-gated screens: ask for a screenshot or a logged-in HTML export; do not log in for the user.
