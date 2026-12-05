---
name: flat-isometric-motion
description: >-
  Draw playful looping flat-isometric SVG illustrations (hopping blocks, wallets, keyboards, mice, terminals,
  coins) for websites and apps. 3D poses are re-projected to 2D paths every frame and animate live in the page
  as an embeddable inline SVG + JS/CSS loop, with velocity-scaled Echo motion blur, reduced-motion support, and
  a 60 rAF budget. Use for isometric / iso / dimetric UI illustrations, bold-outline flat-fill object loops,
  SVG motion blur, 3D-to-2D projection in SVG, GSAP loops in a web page, or reviewing such a scene for stroke,
  paint-order and loop-seam bugs. Optional: export the same scene as a deterministic 60fps H.264 MP4.
---
# Flat isometric SVG motion

Playful flat-isometric SVG illustrations for websites and apps, animated live in the page: inline SVG, a JS/CSS loop, Echo motion blur, reduced-motion support.

This skill is inspired by [@desdivj](https://x.com/desdivj) on X ("Money in motion"). Echo blur and GSAP credits: see [Credits and licenses](#credits-and-licenses).

## Setup

Copy [iso-engine.js](iso-engine.js) and [panel.css](panel.css) into the page folder. [example.html](example.html) is a runnable minimal scene; start from it. [record.cjs](record.cjs) is only needed if you later [export to video](#optional-export-to-video).

GSAP is **not** shipped. Install it next to the page so the scene also opens from `file://` (a CDN tag breaks offline capture, if you export):

```
npm i gsap@3 && cp node_modules/gsap/dist/gsap.min.js ./gsap.min.js
```

Video export additionally needs `playwright-core`, Chrome (or `CHROME_PATH=/path/to/chrome`), and `ffmpeg` — see [Optional: export to video](#optional-export-to-video).

Echo blur is a port of Raphael Salaja's `@web-kits/motion-blur` "Echo" technique. It runs live in the page: the engine draws multiple re-projected SVG copies with plus-lighter. The original package moves HTML layers with DOMMatrix; here each copy is re-projected from the 3D pose at its sub-frame time so trails follow arcs, flips, and tilts. Never substitute a CSS/SVG `blur()` — that smear is isotropic and ignores the path. Export uses the same samples at a fixed 1/60 dt so an MP4 matches playback.

## Process (walk every run)

1. If a reference exists, extract 60fps frames and 2× crops of the fastest moments before writing a line of code. Write down loop length, beats, object list, and palette from the frames. Never trust a prose description of a video.
2. Walk **Object**. Walk **Motion** for each object. Walk **Project vs transform**.
3. Build static geometry once, back to front. Write each moving object as `pose(t) → 3D points`.
4. Re-project every frame into path `d`. Wrap fast objects in `ISO.echo`. Walk **Shutter**.
5. Drive a 2.0s loop (`gsap.timeline({ repeat: -1 }); tl.set({}, {}, 2)`), unless a reference fixes a different length. `onUpdate` calls `render(tl.time())`. Call `ISO.fit(svg)` once: it sets `--k` and `svg.__k`.
6. Walk **Ship in a page**, then **QA**. Export to video is optional and comes after the live scene is done.

## Object

Start from the job, not a catalogue of props.

```
What performs the job?
├── One hero (a wallet that fans cards, a terminal that prints)
├── 0–2 supporting objects that complete the same job (a receipt and a coin)
└── Never a second hero, and never a decorative prop with no settle
```

Pick an object whose job has a start, a travel, and a physical settle. An idle bob with no settle looks unfinished when it loops.

## Motion

```
What is this object doing?
├── Leaving a container or slot
│   └── Pop, then clip the 3D polygons against the exit plane (z >= slotZ) before projecting.
│       Never use an SVG clipPath: it has no depth, so the object will show through the box.
├── Travelling through air
│   └── Ballistic arc: x,y linear in p, z = lerp(z0,z1,p) + 4H p(1-p). Constant horizontal speed
│       is real gravity. In 2:1 dimetric start H at 120 world units — 72 reads as hovering,
│       because +x/−y already walks the object down the screen.
├── Flipping or spinning about one axis
│   └── θ = θ0 + (θ1−θ0) * ease(p). Set θ1 = 2πN + landing tilt so the next phase continues
│       the same orientation. n,a,b = rot([0,0,1]|[1,0,0]|[0,1,0], k, θ); build rings from (c,a,b).
│       Coin that lands: sine.out (spin slows into the tray). Transfer arc: half a turn, linear.
├── Wobbling while flying
│   └── θ = base + 28° * sin(phase + t * freq * 2π)
├── Settling a disc on a floor (Euler's disk)
│   └── α = α0(1−p)^1.6, φ = 2π(1.2p + 2.4p²). Axis [cos φ, sin φ, 0].
│       Height = r sin α + (h/2) cos α so the rim stays on the floor. Start φ = 0 and
│       α0 = the flight's landing tilt; any other hand-off pops.
├── A sheet feeding or curling
│   └── Straight for S units, then a circle of radius R, θ = (s−S)/R. Outline = left edge up
│       + leading edge + right edge down, one polygon, only while the surface faces V.
│       Feed: power1.inOut. Tear-off that leaves the frame: power2.in — acceleration reads as a launch.
├── Standing → flat with yaw
│   └── Quaternion slerp, power2.inOut, then multiply by a yaw quaternion.
├── Fanning or rocking several parts together
│   └── GSAP state {lift, rot}. Rise: power3.out. Fan: back.out(1.3). Fall: power2.in.
│       Pivot a fanned card low (z = 0 at the card centre). A rim pivot opens like a hinge, not a hand.
└── Closing the loop
    └── Swallow, stack, or reset the hero into a container. Never fade the hero out to
        hide the seam — a fade is a cut, not a loop. Supporting glyphs on a static surface
        may fade with the reset; the hero may not.
```

Keep path ends inside their container, or the object pokes out below it.

## Project vs transform

```
Does this outlined shape rotate, flip, curl, or change silhouette?
├── Yes → re-project 3D points to path `d` every frame.
│         SVG transform scale/rotate on an outline stretches the stroke and lies about the
│         silhouette (a flipping coin is not a scaled ellipse).
└── No, it only translates or fades as a rigid 2D sprite (sparkles, impact ticks)
    └── CSS transform + opacity. These also never get Echo blur.
```

Projection: `P(x,y,z) = origin + x·ex + y·ey − (0,z)`. z is up on screen.

```
What kind of isometric?
├── Classic 30° (deeper recede) → ex = (0.866, 0.5), ey = (0.766, −0.643)
└── Default, 2:1 dimetric (pixel-art iso) → ex = (0.894, 0.447), ey = (0.894, −0.447)
```

View vector: `V = norm(cross([ex.x, ey.x, 0], [ex.y, ey.y, −1]))`, flipped so `V.z > 0`. Draw a face only when `dot(normal, V) > 0`. With these bases that is top (+z), front (−y), right (+x). Larger x and smaller y are closer — that is the paint order. When a solid rotates, rotate each face normal and cull again every frame.

Place a sub-object (tray, pouch) with `projector(P([x,y,0]), ex, ey)` so it has local coordinates.

Frame the composition with the viewBox, not by scaling geometry. Stroke `--k` is always `panel-px / 380`, even when the viewBox is tighter than 380, so zoom never fattens the outline. `ISO.fit(svg)` sets both: `--k` on the `<figure>` and `svg.__k = panel width / viewBox width` (screen px per world unit, for blur), and re-measures on resize. Never read layout inside `render`; `ISO.fit` already re-measures on resize. If you export, call the function it returns from `__seek` instead of reading layout there.

Stroke classes must reach every shape tag. `panel.css` sets `vector-effect: non-scaling-stroke` on path, line, polyline, polygon, rect, circle and ellipse; a selector that stops at path/line lets a `<rect>` or `<circle>` scale its stroke with the viewBox.

## Paint

Use the tokens in [panel.css](panel.css). All strokes are `vector-effect: non-scaling-stroke`, round join and cap.

- Main outline `.o`: 3px × k. Detail `.d`: 2px × k, no fill. Small filled parts `.k`: 2px × k. Stitching `.dash`: 1.6px × k, `stroke-dasharray: 5 4`.
- Face shading: top = paper (`#fff`), front = g1 (`#e4e4e4`), right = g2 (`#ccc`). Open-box inner walls: back g2, side g3 (`#a5a5a5`). Slots and holes: solid ink (`#0a0a0a`), no stroke.
- Ground shadow: a solid ink copy of the footprint, offset (−9, +10) screen px, drawn first. Floating shadows: `.cast` (`#646464`) with opacity.
- Disc (coin): two 36-point rings (top and bottom of the thickness) → convex hull = silhouette (g2). Facing ring = face (paper). Inner ring at 0.58 r (`.d`).
- Containers that hold moving objects: `back` (shadow, inner walls, floor), `items`, `front` (outer walls, rims). Re-parent an item when it crosses from one container to another.

Page `#e6e5ea`, panel `#fff`.

### Paint order

Never sort by centre depth. A wide part's centre is nearer than a short neighbour it must cover: on a 60% ANSI layout (61 caps) centre-depth sorting put 8 pairs in the wrong order, the 6.25u space bar painted under the keys behind it.

```
How are the parts laid out?
├── A grid of rows → paint rows far to near (larger y first), then left to right in each row.
└── Axis-aligned footprints {x0,x1,y0,y1} in any layout → ISO.paintOrder(items)
    A is behind B when they are x-separated with overlapping y (smaller x first),
    or y-separated with overlapping x (larger y first). Diagonal pairs have no constraint.
    Pass items row by row; ties keep input order.
```

Run `ISO.overlaps(items)` at build time and throw when it is not `[]`. Overlapping footprints cannot be ordered at all, and the bug shows up as a cap drawn over its neighbour.

Dense grids, organic shells, tone variance, fine details: [reference/drawing.md](reference/drawing.md). Read it when a part count is above ~20 or a silhouette is curved.

## Shutter (Echo)

Echo blur runs live in the page (multiple re-projected SVG copies, plus-lighter). It is not a video-only effect.

`ISO.echo(parent, makeCopy, opts)` and `ISO.travel(a, b, pxPerUnit)` live in [iso-engine.js](iso-engine.js). `makeCopy(g, i)` builds one copy's nodes inside the `<g>` it receives and returns a handle (`{faces, sil}`, any shape); the engine adds `handle.g = g`. `paint(drawAt, streak)` calls `drawAt(handle, u)` with that same handle, `u` in [−0.5, 0.5]. It runs once for copy 0 and again the first time a longer streak needs another copy. Measure streak from 4 corners or 8 rim points, in screen px (`× svg.__k`). A viewBox-unit streak makes blur change with render size.

```
Is ISO.MB.enabled, and is streak (max key-point travel across the open shutter) > 0.5px?
├── No → one sharp copy, no blend mode. This is what keeps rest and slow frames crisp.
└── Yes
    ├── Default (travel, feed, tip, tear-off, settle) → shutter 90°, spacing 1.5
    │     The package default of 180° smears mid-flight items that must stay readable.
    └── Burst or pop that must read as discrete ghosts (fast spin out of a slot)
          → shutter 240°, spacing 4 (pass as the echo opts)
    count = min(16, max(2, ceil(streak / spacing)))
    copy i at u = i/(count−1) − 0.5, opacity = (round((i+1)·255/count) − round(i·255/count)) / 255
    Shares are whole 255ths and sum to 255, so solids stay solid.
    Each copy: mix-blend-mode plus-lighter inside a host with isolation: isolate.
```

How to sample the path:

```
Is pose a pure function of loop time?
├── Yes → drawAt(u) = draw(pose(t + u·win)), win = echo.open() × dt
└── No, it is GSAP state (lift, rot)
    └── state(u) = mix(prev, cur, 1 + u·open). prev is the previous frame's snapshot.
        If you export, __seek must prime prev at t − 1/60 or the captured blur will not match 60fps playback.
```

`dt` is the display frame time: live, the measured delta clamped to [1/240, 1/24]; during capture, exactly 1/60 (`clock.fixed = true`).

Never blur static geometry, sparkles, impact ticks, or glyphs drawn on a static surface.

```
Is part of the hero static while sub-parts move (keys on a case, buttons on a shell)?
├── Yes → the shell is drawn once and never echoed. Each moving part gets its own echo host and its
│         own streak from its own top-face corners. A rebound (back.out(2.4)) is the sub-part's pose,
│         so it blurs only while it travels; the static frames stay identical and the loop seam stays clean.
└── No → one echo host for the hero.

Does a part's peak streak stay under 0.5px at the final render size?
├── Yes → it never blurs by design. Remove its echo host (copies cost DOM); do not lower the 0.5px threshold.
└── No → keep it, and log the peak per part while building.

Does a cast/contact shadow move with the hero?
├── No (static ground shadow) → solid ink, no blur.
└── Yes → blur it with the SAME shutter samples as the hero, but with normal alpha, not plus-lighter:
          count copies, each opacity 0.38 / count^0.62; at rest one copy at 0.38 (pool of 16 paths).
          plus-lighter adds each copy to the white panel behind it, so a translucent shadow washes out.
```

`prefers-reduced-motion: reduce` → `ISO.MB.enabled = false` and pause each timeline on one still pose. Setting shutter to 0 is not enough: per-element opts still blur.

## Ship in a page

The scene is a live web illustration: an inline `<svg>` in a `<figure>`, [panel.css](panel.css), [iso-engine.js](iso-engine.js), and a small script that drives `render(t)` from a looping GSAP timeline. Drop those files into a site, or wrap the same markup and script in a React or HTML component. The illustration stays SVG — do not rasterise it for the page.

- Mount: `<figure><svg viewBox="0 0 380 380" role="img" aria-label="…"></svg></figure>`, then `ISO.fit(svg)` once. The function it returns re-measures on resize; never read layout inside `render`.
- Loop: `gsap.timeline({ repeat: -1, onUpdate: () => render(tl.time()) }); tl.set({}, {}, LOOP)`.
- Reduced motion: `prefers-reduced-motion: reduce` → `ISO.MB.enabled = false` and pause each timeline on one still pose (see **Shutter**).
- Perf: 60 rAF/s, no frame over 20ms. Pause off-screen scenes with IntersectionObserver.
- `window.__seek` is only required for [video export](#optional-export-to-video). Live playback does not need it.

[example.html](example.html) is the minimal pattern.

## QA (block shipping if any fail)

- **Uniform stroke in rotation.** Scrub a flip or tip. Outline width must stay 3px × k; if it fattens or thins, a transform is scaling the path — re-project instead.
- **Loop seam.** Diff frame 0 against frame `LOOP×60` captured in the same session. Chromium rasterises the same path with sub-pixel noise, so a diff of zero is not the bar: on the clean `example.html` it is max channel delta 23/255 on 75 pixels. Fail when any pixel exceeds 48/255, or when a visible pop, a leftover object, or a fade-out of the hero appears. Fix the pose, don't dissolve it.
- **Paint order and footprints.** `ISO.overlaps(items)` is `[]`, and every grid part that overlaps a neighbour in x or y paints after the one behind it.
- **Proportions of organic shells.** Front-half max width is 90–95% of the rear max, and the narrowest waist is at least 85% of the rear max (a scene that passed: 95% and 91%). A smaller front reads as a wedge, not a mouse.
- **Blur only on fast frames.** At rest and mid-slow travel, copy count is 1 and there is no `plus-lighter`. On the fastest frames (pop, tear-off, burst) copy count is ≥ 2 and the trail follows the path, not a Gaussian blob.
- **Compare stills.** Hold reference and replica at the same timestamps (and a no-blur vs blur triplet of each peak frame). Tune shutter on the live scene before shipping (and before re-encoding, if you export).
- **Reduced motion.** With `prefers-reduced-motion: reduce` the panel is a still, `enabled` is false, and no copy uses `plus-lighter`.
- **Live budget.** 60 rAF/s, no frame over 20ms. Pause off-screen scenes with IntersectionObserver.

## Optional: export to video

After the live scene ships, you can capture the same `render(t)` loop as a deterministic 60fps H.264 MP4. Install the extra tools next to the page:

```
npm i playwright-core
```

Capture needs Chrome (or `CHROME_PATH=/path/to/chrome`) and `ffmpeg`. Copy [record.cjs](record.cjs) into the page folder if it is not already there.

`window.__seek(t)` ([example.html](example.html) has a working one) must: `gsap.ticker.sleep()`; for each scene, `tl.pause()`, `tl.totalTime(max(0, t − 1/60), true)`, `prime()`, `tl.totalTime(t, true)`, fix the shutter clock, `render()`.

Never record real-time Playwright video — it stutters. Always step-seek.

```
node record.cjs index.html /tmp/frames 4 1080 1080
DSF=2 node record.cjs index.html /tmp/frames 4 1920 1080
ffmpeg -framerate 60 -i /tmp/frames/f%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p -an -r 60 out.mp4
```

`record.cjs` appends `?cap`, which `ISO.fit` turns into `body.cap`: the square panel fills the shorter viewport side with no rounded corners. For a non-square canvas the panel is centred with page colour beside it, so a 16:9 frame is a composition built from several panels, not a wider panel. `DSF` multiplies the pixel size without changing layout, so `--k` and blur stay identical between 1× and 2×. The script exits 1 on any page error or console error, and when `__seek` is missing.

Render at least two loops (4.0s of a 2.0s cycle). No audio. For a side-by-side vs a reference: `-stream_loop -1` on the reference, `fps=60,crop=W:H:X:Y`, then `hstack`/`vstack`. If you label with `drawtext`, omit `fontfile` — a path with spaces breaks the filter graph.

To capture a true no-blur still, set `ISO.MB.enabled = false`.

Block the encode if any **QA** check fails.

## Pitfalls that change the output

- `{...cfg, e: echo}` will overwrite a field named `e` (an endpoint, an ease). Name the echo handle `fx`.
- `points.map(fn)` passes the index as the second argument; a `pt(p, state = default)` will get a number. Use an explicit lambda.
- Never read layout or `getComputedStyle` inside `render`.
- `pose(t ± win/2)` is called with times below 0 at the loop start. Wrap with `((t % LOOP) + LOOP) % LOOP`; JS `%` keeps the sign, and an unwrapped pose reads as motion at frame 0, so the rest frame blurs.

## Credits and licenses

- This skill: [MIT](LICENSE).
- Inspired by [@desdivj](https://x.com/desdivj) on X ("Money in motion").
- Echo motion blur: port of `@web-kits/motion-blur` by Raphael Salaja, MIT. Notice text in [THIRD_PARTY.md](THIRD_PARTY.md); keep it when you copy `iso-engine.js` elsewhere.
- GSAP 3 is not bundled. It is free for commercial use under the [Standard "No Charge" licence](https://gsap.com/standard-license/): not for no-code animation builders that compete with Webflow, and the banner in `gsap.min.js` stays.
