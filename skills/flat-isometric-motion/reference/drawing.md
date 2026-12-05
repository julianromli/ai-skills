# Drawing reference: dense grids, organic shells, tone, details

Read after the Paint section of SKILL.md. Every number below was used in a finished scene (60% keyboard, gaming mouse).

## Dense grids (20+ similar parts: keycaps, tiles, buttons)

A 3px outline on every part makes a grid read as noise. Split the stroke by role:

```
Is the part the hero shell (case, tray, body)?
├── Yes → 3px × k outline (.o), traced once around the silhouette of the shell.
└── No, it is one of many repeated parts
    └── .ks: 1.15px × k, silhouette of the part only (the outer edge of top + visible sides).
        Faces carry no stroke. Edges between a cap's own faces are made by the g1/g2 fill step.
```

Why: at 15 caps across a 380 panel each cap is ~18 world units wide. Two 3px strokes with a 0.1u gap fill the gap with ink; at 1.15px the 0.1u gap still shows the plate behind it.

- Gap between parts: 0.1u of the part pitch. Fill the plate under them mid grey (`#8a8a8a`, no stroke) so the gap reads as depth, not as white.
- Part top taper: inset 0.06u per side from base to top, so each cap shows a visible wall.
- Footprints must satisfy `ISO.overlaps(items) === []` (SKILL.md, Paint order).

## Tone variance

One tone set for every part reads flat. Step the tone, never change the hue.

| Part | top | front | right |
|---|---|---|---|
| Normal | paper `#fff` | g1 | g2 |
| Modifier / secondary part | g1 | g2 | g3 |
| Pressed (depth > 0.6 world units, 20% of travel) | top g3, sides unchanged | | |

The surface a hero sits on is one step darker than the hero: pad top g1 under a paper mouse. The pad's own ground shadow is `.cast` at 0.32 opacity instead of solid ink, so the hero's shadow (0.38) stays the darkest.

## Organic shells (mouse, bar of soap, handheld)

Do not stroke every face, and do not outline the convex hull. Per-face strokes draw the mesh; a hull fills the concave waist and flips the silhouette.

1. Build a lofted mesh: ~56 stations along the length × ~30 samples across the arc, in a local (y along length, φ across the arc) parameter space. Half-width and height are Hermite curves over the length.
2. Each frame, project the mesh and keep quad `(i, j)` when its signed screen area × the area sign measured once on the hump at yaw 0 is > 1e-4.
3. Fill visible quads in three tone bands (paper top, g1 mid flank, g2 low flank). Give each fill a same-colour 0.7px × k hairline so mesh seams never show; no ink between bands.
4. The outline is the **true silhouette**: the edge of a visible quad whose neighbour is hidden or off the mesh. Stroke those edges only, 3px × k.
5. Parting lines (`.seam`, 1.4px × k) are sampled on the surface in (y, φ), so they follow the curvature.

Proportion check before animating (SKILL.md, QA): front-half max width 90–95% of the rear max; narrowest waist ≥ 85% of the rear max.

## Details

```
Which detail is it?
├── Parting line or seam → .seam token, 1.4px × k, round caps, fill none. Lift 0.1u off the surface along the normal.
├── Hole or slot narrower than 4px at 380 (twice the 2px detail stroke) → solid ink fill (.ink), no stroke. A stroke wider than the hole closes it into a blob.
├── Fine ribs (wheel notches, knurling) → .rib, 1.05px × k. Draw a rib only when dot(direction, V) > 0.02, so the back half never shows.
├── Part on a curved wall (pill, button, label) → sample its outline in the wall's own (y, φ) space, project each point
│   after lifting it 0.3u along the surface normal. Never project a flat shape and hope it hugs the curve.
└── Tick or sparkle that marks an action → anchor it to the projected 3D point where the action happens (the contact
    point on the part), not to the part's centre, and compute that point in the pose function so it travels with the part.
```
