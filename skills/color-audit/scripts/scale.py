#!/usr/bin/env python3
"""Build a 50-900 scale from one brand color, the way Isaac's article does it, and a perceptual alternative.

article method: stack the brand color over a BLACK frame and lower its opacity in 20% steps
(80/60/40...) for the dark steps; over WHITE for the light steps. Pick a step instead of inventing a shade.
oklch method: same hue, even steps in perceived lightness (use when you need steps that look evenly spaced).

  scale.py "#2563eb"                 -> prints both scales as JSON-ish table
  scale.py "#2563eb" --css brand     -> CSS custom properties (--brand-50 ... --brand-900) in oklch
  scale.py "#2563eb" --tint-neutrals -> neutral ramp tinted toward the brand hue
"""
import sys, json, argparse
sys.path.insert(0, __import__("os").path.dirname(__file__))
from colorlib import *

STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900]
# opacity of the brand over white (light steps) / over black (dark steps). 500 = the brand color itself.
LIGHT_ALPHA = {400: 0.80, 300: 0.60, 200: 0.40, 100: 0.20, 50: 0.10}
DARK_ALPHA = {600: 0.88, 700: 0.72, 800: 0.56, 900: 0.40}

def article_scale(brand_hex):
    b = rgb_of(brand_hex); out = {500: hex_of(b)}
    for s, a in LIGHT_ALPHA.items(): out[s] = hex_of(composite(b, a, [255, 255, 255]))
    for s, a in DARK_ALPHA.items(): out[s] = hex_of(composite(b, a, [0, 0, 0]))
    return dict(sorted(out.items()))

def oklch_scale(brand_hex):
    L0, C0, H = lch(rgb_of(brand_hex))
    Ls = {50: .975, 100: .94, 200: .88, 300: .80, 400: .70, 500: L0, 600: L0 - (L0 - .35) * .28, 700: L0 - (L0 - .35) * .55, 800: L0 - (L0 - .35) * .8, 900: .30}
    Ls[500] = L0
    # keep strictly monotonic
    keys = sorted(Ls); prev = 2
    for k in keys:
        Ls[k] = min(Ls[k], prev - 0.03) if k != 500 else min(Ls[k], prev - 0.03); prev = Ls[k]
    out = {}
    for s in STEPS:
        L = Ls[s]; peak = 1 - abs(L - L0) / 0.6   # chroma peaks mid-ramp, falls at both ends
        C = C0 * max(0.18, min(1, peak)) if s != 500 else C0
        out[s] = hex_of(oklch_to_rgb_in_gamut(L, C, H))
    return out

def nearest_step(color_hex, scale):
    c = rgb_of(color_hex)
    best = min(scale.items(), key=lambda kv: deltaE(c, rgb_of(kv[1])))
    return best[0], best[1], deltaE(c, rgb_of(best[1]))

def underlay_fit(color_hex, brand_hex):
    """Is color = brand at alpha over black or white? returns (base, alpha, dE) or None."""
    c, b = rgb_of(color_hex), rgb_of(brand_hex); best = None
    for base, name in (([0, 0, 0], "black"), ([255, 255, 255], "white")):
        for a in [x / 100 for x in range(5, 101, 1)]:
            d = deltaE(c, composite(b, a, base))
            if best is None or d < best[2]: best = (name, a, d)
    return best if best and best[2] < 0.025 else None

def tinted_neutrals(brand_hex, chroma=0.012):
    L0, C0, H = lch(rgb_of(brand_hex))
    return {s: hex_of(oklch_to_rgb_in_gamut(L, chroma if 0.1 < L < 0.99 else 0.004, H))
            for s, L in {50: .985, 100: .96, 200: .92, 300: .86, 400: .72, 500: .58, 600: .46, 700: .37, 800: .27, 900: .19, 950: .145}.items()}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("brand"); ap.add_argument("--css"); ap.add_argument("--tint-neutrals", action="store_true")
    a = ap.parse_args()
    A, O = article_scale(a.brand), oklch_scale(a.brand)
    if a.css:
        for s, h in O.items():
            L, C, H = lch(rgb_of(h)); print(f"--{a.css}-{s}: oklch({L:.3f} {C:.3f} {H:.1f});  /* {h} */")
    else:
        print("step  article(underlay)  oklch(even lightness)")
        for s in STEPS: print(f"{s:>4}  {A.get(s,'-'):<18} {O[s]}")
    if a.tint_neutrals:
        print("tinted neutrals:", json.dumps(tinted_neutrals(a.brand)))
