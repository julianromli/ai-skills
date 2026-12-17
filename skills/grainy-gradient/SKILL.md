---
name: grainy-gradient
description: >-
  Use this when making soft, premium gradient backgrounds or covers (ElevenLabs
  / macOS wallpaper style) - blurred color blobs (or the Light leak diagonal
  beams) plus a fine grain noise layer, optional thin white line patterns, in
  HTML/CSS/Canvas with no images.
---
# Grainy gradient (ElevenLabs-style covers)

Source: @ianneo_ai breakdown of ElevenLabs blog covers (https://x.com/ianneo_ai/status/2113225499556381172).

## Ask before building
Run this before generating anything. Ask in numbered plain text, no widgets. Do not build until the user replies.
1. Skip any question the request already answers. If every question is answered, build straight away.
2. Give each question your own recommendation from what you can already see: the project, its brand colors, the surrounding UI, and the preset guide below. Write it as "Recommended: ..., because ...".
3. Say that answering "ikut rekomendasi" (or "go with the recommendations") accepts every recommendation.
4. Ask at most 5 questions. After the reply, build with the answers and fill any gap with its recommendation.

Ask:
1. Where is it used? Hero, card, cover, background, or social asset. Size or aspect ratio if known.
2. Which preset or mood? Cover blobs or Light leak (see Presets).
3. Palette: keep the preset colors, or use brand colors? Name them if known.
4. Static or animated?
5. Light or dark surface around it, and does text or UI sit on top? If yes, where?

Example:
1. Where is it used? Recommended: social asset, 1:1, because the request is for an Instagram post.
2. Which preset? Recommended: Light leak, because the brand UI is muted and calm, and the post is a product panel.
...
Answer "ikut rekomendasi" to accept all recommendations.

## Presets
- Cover blobs (default): the original look. 4 soft blobs over a light-cool-top, dark-warm-bottom base, optional white line patterns. Recommend for square covers, blog and card art, colorful or warm moods, and when the reference is a sky-over-ground gradient.
- Light leak (alias: light streak): diagonal beams of light, running from upper left to lower right, like light through frosted glass. Muted slate and silver with a dark maroon wedge and indigo-slate. Recommend for product panels, social ads, image panels next to copy, calm or premium-tech moods, and when the user asks for light streaks, light leaks, frosted light, or the ElevenLabs "Ask Architect" look. Not a round-blob mesh.

## Why it looks premium
1. Color: 4-5 big color blobs overlap. Edges blur fully. No visible shapes.
2. Direction: top is light and cool. Bottom is dark and warm, like sky over ground.
3. Palette: use only neighbor hues on the color wheel (analogous). Example: blue-grey to sand-yellow to orange-red. Green goes only with blue and yellow.
4. Grain (the most important part): a 1-physical-pixel grey noise layer over everything. It shows in bright areas and almost disappears in dark areas. Grain breaks color banding and removes the plastic look, so the result feels like paper or out-of-focus film.
5. Optional pattern: thin white lines on top: rays, concentric contours, sound-wave lines, dot grid, lens shapes.

## Build recipe (HTML + CSS + Canvas, no images, no libraries)
1. Base: one top-to-bottom linear-gradient. Light and cool at the top, dark and warm at the bottom.
2. Blobs: stack 4 large radial-gradient layers that fade to transparent. Put them at the corners and edges, not the center.
3. Grain: draw a 128x128 random greyscale noise tile on a canvas. Tile it over the whole area with `mix-blend-mode: overlay` and `opacity: 0.4`. Size the canvas by `devicePixelRatio`, so 1 noise pixel = 1 physical pixel.
4. Pattern (optional): inline SVG of white lines. Stroke width 0.8px, opacity about 0.3. Use a radial `mask-image` so the center stays clear for text.
5. Text: white, centered, Inter 400, font size about 8% of card width, max 2 lines.
6. Card (for covers): radius 20px, inner 0.5px faint black border.
7. Motion (optional): blobs drift and scale a little over 20-28s with CSS animation. On hover, blobs move toward the cursor, the pattern moves a little the other way, and a soft light fades in at the cursor. Use a spring (stiffness 70, damping ratio 0.86) for smooth start and stop. Return to rest on leave.
8. Accessibility: turn off all motion under `prefers-reduced-motion`.

## Tuning that works (tested against the reference)
- Grain range: do not use full 0-255 noise. Keep values in about 128 +/- 70. Full range at overlay 0.4 is too heavy and speckles saturated colors.
- Blob placement: place each blob at the height of its color band. Cool colors go at the top corners. The brightest accent goes at mid-height on a side edge. The darkest warm color goes below the bottom edge. If you only follow "corners and edges", the warm color spreads too far up.
- Dark floor: keep the bottom 15-20% dark. Give the base gradient several stops (for example 0, 30, 55, 78, 100%), not only two colors.
- Blob size: about 90-100% of the card. Fade each radial-gradient to 0 alpha over several stops. Add a small blur of about 15-20px.
- Pattern mask: about `radial-gradient(ellipse 50% 46%, transparent 30%, #000 100%)`.
- Rays: start the ray origin well below the card, or the lines bunch into a busy point.
- Lenses: use 12 or more, spread around the edges.
- Hover distance: blobs move about 9% of the card. The pattern moves about 3% the other way. Run the spring on a wrapper element, not on the blobs, so it does not fight the CSS drift animation.
- Pattern order in the reference: card 2 rays, card 3 concentric contours, card 4 sound-wave lines, card 5 dot grid, card 6 lenses.
- Working example: `examples/index.html` in this skill folder.

## Palettes from the post (top to bottom)
- purple-pink to orange-gold
- grey-blue to deep brown
- mist-blue to deep sea blue
- mist-blue to ink green
- lavender to midnight purple
- sky-grey to rust red

## Copy-paste prompt (from the post, translated)
Build a 3x2 wall of square cover cards in HTML + CSS + Canvas. Each card has only two lines of white English text in the center. The background is a soft gradient with grain. Use no images.
1. Card radius 20px, inner 0.5px faint black border. Text Inter 400, size 8% of card width, centered.
2. Background: first a top-to-bottom linear gradient, light and cool at the top, dark and warm at the bottom. Then 4 large radial-gradient blobs with faded edges, at the corners and edges. Use only adjacent hues on the color wheel, one set per card: purple-pink to orange-gold, grey-blue to deep brown, mist-blue to deep sea blue, mist-blue to ink green, lavender to midnight purple, sky-grey to rust red.
3. Use canvas to generate 128x128 greyscale random noise, tile it over the card, mix-blend-mode overlay, opacity 0.4. Size by devicePixelRatio so one noise pixel = one physical pixel.
4. On cards 2-6, add a thin white SVG line pattern, in this order: rays, concentric contours, sound-wave lines, dot grid, lenses. Line width 0.8px, opacity about 0.3, radial mask to keep the center clear for text.
5. Blobs drift and scale slightly with CSS animation over 20-28s. On hover, blobs shift toward the cursor, the pattern shifts a little the other way, and a soft glow fades in at the cursor; return to rest on leave. Use a spring (stiffness 70, damping ratio 0.86) for smooth start and stop.
6. Turn off all motion when prefers-reduced-motion is on.
Output one single HTML file with no external libraries.

## Preset: Light leak (light streak)
Reference: ElevenLabs Instagram story ad, "Eleven Agents / Ask Architect", right image panel. Diagonal beams from upper left to lower right, with a crisp silver beam edge and a thin second streak. Not round blobs.
Working example: `examples/light-leak.html` in this skill folder. Tuned on a 640x657 panel, the reference panel size.

### Build
1. Draw the art as one inline SVG stretched over the panel (`viewBox="0 0 100 100"`, `preserveAspectRatio="none"`). Put the canvas grain on top, same tile as the covers.
2. Base rect, gradient across the beams at 41deg (SVG line from (17.2, 69.8) to (82.8, 30.2)): #97a4b8 0%, #a3afbc 45%, #a9b8c0 75%, #9fb0bc 100%. This is the pale lower half.
3. Halo, a soft blurred copy underneath. Lower band layer, same 41deg line: #97a4b8 0%, #a6b3bd 40%, #a9b8c0 58%, #93a4b6 70%, #6b7a9c 80%, #4a5480 90%, #56608c 100%. Vertical mask, user space y 0 to 100: opacity 0 at 30%, .45 at 46%, .8 at 60%, 1 at 72%, .45 at 84%, .10 at 94%, .08 at 100%. This keeps the indigo-slate on the lower right, but lighter toward the bottom than before.
4. Halo top band layer, same 41deg line: #8b99b3 0%, #93a0b6 14%, #9aa7b8 22%, #a3b1bd 30%, #9daeb9 36%, #747d89 42%, #4a4048 48%, #2e1822 54%, #2e151c 60%, #2e1622 68%, #30233a 78%, #33355e 88%, #3d4270 100%. Vertical mask (shared with the sharp core): opacity 1 from 0 to 36%, .72 at 50%, .32 at 62%, 0 at 74%. Blur the halo's lower and top band layers together with `feGaussianBlur stdDeviation="3.2"`.
5. Sharp core on top of the halo, same vertical mask as step 4, blurred only `feGaussianBlur stdDeviation="1.5"`. Same 41deg line: #8e9cb4 0%, #96a3b6 12%, #9ca9b8 20%, #a2b1bd 26%, #a0b2bd 29%, #97a9b5 32%, #8b9aa8 35%, #8292a2 37%, #74849a 41%, #70829c 44%, #6a7d9a 47%, #607494 50%, #52628a 53%, #454a6c 56.5%, #352838 60%, #311722 64%, #2e111b 68%, #2e1520 73%, #31243a 79%, #383c66 86%, #454d7c 100%. The silver beam stays bright to about 29% and drops between about 32% and 38%, which gives the crisp right edge. From about 41% to 50% is a slate gap (#74849a to #607494, the v37 values), a little more blue than in v41, which brings the edge crispness back. Then the dark maroon wedge from v41.
6. Second streak on top, same 41deg line, a thin soft band separated from the beam edge: #7aa4dc at 0 opacity at 55.2%, #8ab2e4 at .38 opacity at 56.4%, #98bcea at .52 opacity at 57.3%, #8ab2e4 at .36 opacity at 58.2%, #7aa4dc at 0 opacity at 59.4%. Blur `feGaussianBlur stdDeviation="1.3"`. Vertical mask: opacity 1 from 0 to 30%, .6 at 46%, 0 at 60%. It sits to the right of the main beam edge with a visible slate gap between them, and fades out around 60% of the height.
7. Draw every rect larger than the viewBox (x and y -30, size 160) so the blur never fades the panel edges.
7a. Striations, two groups drawn on top of the streak and under the shade in 7b. Each group is one linear gradient on the same 41deg line, so every line runs parallel to the beams (about 49deg from vertical). Each line is a narrow triangular stop: opacity 0 at center minus half-width, peak at the center, 0 at center plus half-width. Positions below are percent across the beams, widths are the full width (twice the half-width).
   - Beam group (`strBeam`), masked with the sharp core's vertical mask (opacity 1 from 0 to 36% height, .72 at 50%, .32 at 62%, 0 at 74%), so the lines fade down the beam. Blur `feGaussianBlur stdDeviation="0.6"`. 19 lines across the beam zone, alternating light and dark: light silver/cyan #d6e2ec at 3.0% (width 1.0, opacity .162), dark #1e2436 at 6.2% (0.8, .108), light #d2e4ee at 8.8% (1.2, .176), dark at 11.8% (0.8, .108), light #d2e4ee at 14.0% (1.4, .189), dark at 17.0% (0.8, .121), light #cfe2ee at 19.6% (1.0, .176), dark at 22.6% (1.2, .121), light #cfe2ee at 25.0% (0.8, .189), dark at 27.2% (1.0, .121), light #c8e0ec at 29.6% (0.8, .203), light cyan #bfe0ee at 31.8% (0.6, .27, the brightest, right at the beam edge), dark #1c2234 at 33.6% (0.8, .149), light #b6d8ea at 35.6% (0.8, .203), dark at 38.0% (1.0, .135), light #a8c8e4 at 40.4% (0.8, .162), dark at 43.2% (1.0, .108), light #a8c8e4 at 46.2% (0.8, .135), dark at 49.6% (1.0, .095). Plus 6 faint lines in the dark top to the right: muted blue #8a9ccc at 62.0% (1.0, .08), dark #1c2238 at 66.0% (0.8, .07), #8a9ccc at 70.0% (1.2, .07), dark at 74.5% (0.8, .06), #8a9ccc at 79.0% (1.0, .06), dark at 84.0% (1.0, .05).
   - Lower group (`strLow`), masked with the lower band's vertical mask (0 at 30% height, .45 at 46%, .8 at 60%, 1 at 72%, .45 at 84%, .10 at 94%), so the lines show in the lower half and fade toward the bottom. Blur `feGaussianBlur stdDeviation="0.8"`. 14 lines: light #e0e8ee at 4.0% (1.0, .189), dark #2a3044 at 8.5% (0.8, .135), light at 13.0% (1.2, .189), dark at 18.0% (0.8, .135), light at 22.5% (1.0, .189), dark at 27.5% (1.2, .135), light #dce8f0 at 32.0% (0.8, .189), dark at 37.0% (1.0, .135), light #dce8f0 at 42.0% (1.2, .162), dark at 48.0% (0.8, .135), light #c8d4ec at 54.0% (1.0, .162), dark #242a44 at 61.0% (1.2, .135), light #c8d4ec at 69.0% (1.0, .135), dark at 77.0% (1.0, .108).
7b. Far upper-left shade on top of everything: a radial gradient centered at (0, 0) with radius 18 in viewBox units, #4a566c at .5 opacity at the center, .22 at 55%, 0 at the edge. It darkens only the far upper-left corner to slate and fades out before the main beam.
8. Grain: the cover tile (128x128, 128 +/- 70), `mix-blend-mode: overlay`, but `opacity: .14`, not .4.
9. Static. No animation in the tuned version.
10. If the user asks for animation: drift the band group slowly, 24s ease-in-out alternate, by at most 2% of the panel, and turn it off under `prefers-reduced-motion`. Not tested against the reference.

### Tuning that works (tested against the reference)
- Angle: the beams lean about 49deg from vertical toward the lower right. Across the beams the gradient runs at 41deg in CSS terms (lower left to upper right).
- Streaks, not blobs: one linear gradient across the beams makes all bands at once. Stacked radial blobs read as a mesh and lose the beam look.
- Two band layers: the top colors (maroon) and the lower colors (indigo) differ along the beam, so one gradient cannot do both. Cross-fade them with vertical masks.
- Mask units: keep the vertical masks in `gradientUnits="userSpaceOnUse"` from y 0 to 100. The default objectBoundingBox maps stops to the oversized rect, so the fades land too low and the bottom right stays too dark.
- Fade: the dark top fades out between about 36% and 74% of the height. The lower indigo comes in from about 30% and fades toward the bottom.
- Blur: the halo stays at stdDeviation 3.2 so the large fields stay soft. The sharp core uses 1.5, which gives the main silver beam a crisp right edge. A single layer at 3.2 was too soft, and Faiz asked for a sharper beam like the reference.
- Second streak: v41 widened and softened it (51.5% to 60%, blur 2.2, peak .82), and it merged into the beam edge as one blue band. v50 makes it thin again and moves it right: 55.2% to 59.4%, blur 1.3, peak .52 (#98bcea). That leaves a visible gap between the beam edge and the streak, like the reference. Keep it thin; widening it or raising its opacity past about .6 starts to merge it with the edge again.
- Beam edge: v41 made the core stops from 41% to 50% less blue to drop the cyan at the edge, but the result read soft. v50 puts back the v37 values (#74849a to #607494) with core blur 1.5. The crispness now comes mostly from the striations, as in the reference, not from one hard edge.
- Striations: 39 lines in total, 19 across the beam zone, 6 faint ones in the dark top to the right, and 14 in the lower half. Widths vary from 0.6% to 1.4% across the beams, spacing from about 1.8% to 4.5%, and light and dark lines alternate. Peak opacities are .16 to .27 for the beam lines (.27 only on the thin cyan line at 31.8%), .05 to .08 in the dark top, and .11 to .19 in the lower half. Blur 0.6 for the beam group and 0.8 for the lower group, inside the 0.4 to 1.0 range. The vertical masks fade every line along its length, which keeps them from reading as drawn lines or a barcode. Raising the beam opacities much past these values starts to look striped.
- Dark wedge: the core stops from 60% to 79% and the halo top stops at 68% and 78% are deeper maroon with less blue.
- Far upper left: the radial shade in step 7b. An earlier try that darkened the top-left stops of the beam itself dulled the main beam, so the shade is limited to the corner.
- Lower right: the lower band mask now ends at .10 at 94% and .08 at 100% (was .55 at 86% and .25 at 100%), and the dark top fades out by 74% of the height (was 80%). This lightens the lower right toward the reference.
- Grain: overlay .4 is much heavier than the reference, which has very fine grain. Use .14.
- Aspect ratio: the stretched viewBox keeps the layout on wide and tall panels. Beams get flatter on wide panels and steeper on tall ones, and still read as light leaks. Checked at 1280x640 and 390x780.
- Brand colors: keep the lightness structure (pale lower half, dark top, one dark accent wedge) and swap hues. Keep the accent muted.

### Text on top
Measured on the render, WCAG contrast:
- White text: safe in the dark upper right (worst 5% of pixels 7.4:1 on the sharper render; it was 8.6:1 before). Not safe on the pale beam at the upper left or on the pale lower half (about 2:1).
- Near-black text (#111114): safe on the pale lower left (worst 5% 6.9:1). Not safe on the dark top.
- If text crosses both, put it on a solid surface, like the white pill in the reference.

## Adapt it
- Change the palette to the brand, but keep the analogous-hue rule and the light-cool-top, dark-warm-bottom rule. For Light leak, follow its own palette note instead.
- For video or static export, keep the grain and render at the final pixel size so grain stays 1px.

## Check before delivery
- Zoom to 200%: grain must be fine and even, with no banding.
- No hard blob edges. Max 3 hue families per card.
- Text stays readable on the lightest area.
- Light leak: beams run upper left to lower right, grain stays fine (overlay .14), and text follows "Text on top".
