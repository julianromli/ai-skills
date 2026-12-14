---
name: plus-lighter-text
description: >-
  Use mix-blend-mode: plus-lighter on text over colored, gradient, image, or
  textured backgrounds instead of lowering opacity, so the text adds light
  and picks up the background color instead of looking muddy. Based on Emil
  Kowalski's X post (https://x.com/emilkowalski/status/2132510977698783668)
  and its comparison video (opacity: 0.5 vs plus-lighter on a blue gradient;
  a dark textured nav labelled color-dodge then plus-lighter). Use when
  styling softened or secondary text, headlines, or nav links on colored
  backgrounds, when text on a gradient looks dull, washed, or muddy, or when
  asked about plus-lighter, color-dodge, blend modes on text, translucent or
  faded text, or text that should behave like light. Includes the CSS, a
  decision flow for dark vs light backgrounds, a fallback, and contrast
  checks.---

# Plus-lighter text on colored backgrounds

Source: Emil Kowalski on X, https://x.com/emilkowalski/status/2132510977698783668 (14 Dec 2026). The post text, plus what its 8.5 s video shows.

> A little design detail I love: using mix-blend-mode: plus-lighter on text over colored backgrounds.
>
> Opacity mixes text and background colors which can look muddy. Plus-lighter adds the text color to the background, making it behave more like light.
>
> Opacity vs plus-lighter: [video]

## The rule

When text sits on a colored, gradient, or textured background and should read as softened or secondary (the look people usually get from `opacity` or a translucent white), use `mix-blend-mode: plus-lighter` on the text instead of lowering its opacity.

- **Opacity mixes.** The result is `alpha * text + (1 - alpha) * background`. The background pulls the text toward its own hue and the text loses brightness, which can look muddy. In the video the `opacity: 0.5` headline on a blue gradient turns a dull, flat light blue.
- **Plus-lighter adds.** The result is `min(1, background + text)` per channel. The text gets brighter, never darker, and takes on the color behind it, so it behaves more like light on the surface. In the video the same headline becomes a brighter, cleaner, slightly glowing light blue that still belongs to the gradient.

## What the video shows

Split screen, same background and same text in both halves. Top half is labelled `opacity: 0.5`. Bottom half uses the blend.

1. **0-5 s, blue gradient** (deep blue top-left to light blue bottom-right, with a soft diagonal light streak that moves). Large centered headline, three lines: "Get AI to build the interface you actually had in mind". Bottom label: `mix-blend-mode: plus-lighter`. The plus-lighter headline is clearly brighter and more luminous than the opacity one, and it shifts as the light streak passes behind it.
2. **5-8.5 s, dark textured background** (near-black green with a fine pattern and thin diagonal lines). A monospace nav row: "Home  Skills  Open source  Lab  Newsletter". Bottom label shows two declarations, in this order:
   ```css
   mix-blend-mode: color-dodge;
   mix-blend-mode: plus-lighter;
   ```
   The blended nav text is brighter and slightly tinted by the green background; the `opacity: 0.5` nav is a flat grey.

Reference frames: `reference/blue-opacity-vs-plus-lighter.jpg`, `reference/dark-opacity-vs-blend.jpg`, `reference/video-frames-sheet.jpg` (1 frame/sec).

## How to apply

```css
.headline-on-color {
  color: #fff;                    /* or a light grey; see tuning */
  mix-blend-mode: plus-lighter;   /* instead of opacity: 0.5 */
}

/* Fallback for engines without plus-lighter, as labelled in the video's dark scene */
.nav-on-dark {
  mix-blend-mode: color-dodge;
  mix-blend-mode: plus-lighter;
}

/* Keep the blend inside its own surface when the text should not blend with the page behind */
.stage {
  isolation: isolate;
}
```

Decision flow:

```
Text on a colored / gradient / image / textured background, meant to look softened or secondary?
├── No (primary text that must keep an exact color) → normal color, no blend, no opacity.
└── Yes
    ├── Background is dark or mid-tone → mix-blend-mode: plus-lighter.
    ├── Background is light or very bright → plus-lighter clips toward white and the text can vanish.
    │     Use a solid color with checked contrast instead.
    └── Need a fallback for old engines → put mix-blend-mode: color-dodge on the line before plus-lighter.
```

Tuning the strength: plus-lighter adds the text's own color value, so a darker text color adds less light and looks softer, and white adds the most. Start from the opacity level you were replacing (the video compares against `opacity: 0.5`) and adjust the text grey until the brightness matches the intent. The video does not show the text color used on the blended halves, so treat the grey as something to tune by eye, not a fixed value.

## Checks before shipping

- Compare side by side with the opacity version on the real background; the plus-lighter text should look brighter and tinted by the background, not flat or grey.
- Check contrast at the darkest and brightest spots the text can sit on, including moving backgrounds and narrow screens. The rendered color depends on the background, so contrast is not fixed.
- Confirm `plus-lighter` is applied (computed style) and that no ancestor opacity, filter, or blend creates an unexpected stacking context.
- Use `isolation: isolate` on the container if the text blends with something outside its intended surface.
- Keep it to the text that needs it; blending can cost compositing performance on large or animated areas.

## Caveats

- The post gives no code beyond the property name. The exact text color, and whether opacity was also set on the blended text, are not stated.
- The two-line `color-dodge` then `plus-lighter` label appears only in the video's dark scene. Reading it as a fallback pair is an inference.
- Pixel measurements of the frames support the opacity half being white at about 0.5, but the blend-half match was not verified by re-rendering.
