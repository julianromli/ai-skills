"""Color math + naming helpers shared by color-audit scripts. numpy only."""
from __future__ import annotations
import math, re
import numpy as np

# ---------- sRGB <-> OKLab / OKLCH ----------
def _lin(c):
    c = np.asarray(c, dtype=float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def _delin(c):
    c = np.asarray(c, dtype=float)
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

def rgb_to_oklab(rgb):
    """rgb: (...,3) in 0..255 -> (...,3) OKLab"""
    rgb = np.asarray(rgb, dtype=float) / 255.0
    r, g, b = _lin(rgb[..., 0]), _lin(rgb[..., 1]), _lin(rgb[..., 2])
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_], axis=-1)

def oklab_to_rgb(lab, clip=True):
    lab = np.asarray(lab, dtype=float)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    out = _delin(np.stack([r, g, bb], axis=-1)) * 255.0
    return np.clip(out, 0, 255) if clip else out

def oklab_to_oklch(lab):
    lab = np.asarray(lab, dtype=float)
    C = np.hypot(lab[..., 1], lab[..., 2])
    H = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    return np.stack([lab[..., 0], C, H], axis=-1)

def oklch_to_oklab(lch):
    lch = np.asarray(lch, dtype=float)
    h = np.radians(lch[..., 2])
    return np.stack([lch[..., 0], lch[..., 1] * np.cos(h), lch[..., 1] * np.sin(h)], axis=-1)

def rgb_to_oklch(rgb):
    return oklab_to_oklch(rgb_to_oklab(rgb))

def oklch_to_rgb_in_gamut(L, C, H):
    """Clamp chroma (keeping L,H) until in sRGB gamut."""
    lo, hi = 0.0, C
    def inside(c):
        lab = oklch_to_oklab([L, c, H])
        L_, a, b = lab
        l_ = L_ + 0.3963377774 * a + 0.2158037573 * b
        m_ = L_ - 0.1055613458 * a - 0.0638541728 * b
        s_ = L_ - 0.0894841775 * a - 1.2914855480 * b
        l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
        rgb = [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
               -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
               -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s]
        return all(-1e-4 <= v <= 1 + 1e-4 for v in rgb)
    if inside(C):
        c = C
    else:
        for _ in range(24):
            mid = (lo + hi) / 2
            if inside(mid): lo = mid
            else: hi = mid
        c = lo
    return oklab_to_rgb(oklch_to_oklab([L, c, H]))

def hue_diff(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)

def deltaE(rgb1, rgb2):
    a, b = rgb_to_oklab(rgb1), rgb_to_oklab(rgb2)
    return float(np.linalg.norm(a - b, axis=-1))

# ---------- WCAG ----------
def rel_lum(rgb):
    rgb = np.asarray(rgb, dtype=float) / 255.0
    r, g, b = _lin(rgb[..., 0]), _lin(rgb[..., 1]), _lin(rgb[..., 2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def contrast(fg, bg):
    l1, l2 = float(rel_lum(fg)), float(rel_lum(bg))
    if l1 < l2: l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)

def hex_of(rgb):
    r, g, b = [int(round(float(x))) for x in rgb[:3]]
    return "#%02x%02x%02x" % (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))

def rgb_of(hexstr):
    h = hexstr.lstrip("#")
    if len(h) == 3: h = "".join(c * 2 for c in h)
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]

def hsl_l(rgb):
    r, g, b = [x / 255 for x in rgb[:3]]
    return (max(r, g, b) + min(r, g, b)) / 2

def composite(fg_rgb, a, bg_rgb):
    return [fg_rgb[i] * a + bg_rgb[i] * (1 - a) for i in range(3)]

def lch(rgb):
    v = rgb_to_oklch(rgb)
    return float(v[0]), float(v[1]), float(v[2])

def fix_contrast_L(fg, bg, target=4.5):
    """Report-only suggestion: move OKLCH L of fg (keep H, clamp C) until ratio >= target."""
    L, C, H = lch(fg)
    bgL = lch(bg)[0]
    direction = -1 if bgL > 0.6 else 1
    for i in range(0, 101):
        L2 = min(1, max(0, L + direction * i * 0.01))
        rgb = oklch_to_rgb_in_gamut(L2, C, H)
        if contrast(rgb, bg) >= target:
            return hex_of(rgb)
    return None

# ---------- k-means in OKLab (numpy) ----------
def kmeans(X, k=8, iters=14, seed=7, weights=None):
    rng = np.random.default_rng(seed)
    n = len(X)
    if n == 0:
        return np.zeros((0, 3)), np.zeros(0, int)
    cent = [X[rng.integers(n)]]
    for _ in range(1, k):
        d2 = np.min(((X[:, None, :] - np.array(cent)[None]) ** 2).sum(-1), axis=1)
        p = d2 / d2.sum() if d2.sum() > 0 else None
        cent.append(X[rng.choice(n, p=p)] if p is not None else X[rng.integers(n)])
    cent = np.array(cent)
    for _ in range(iters):
        d = ((X[:, None, :] - cent[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(len(cent)):
            m = lab == j
            if m.any(): cent[j] = X[m].mean(0)
    return cent, lab

# ---------- naming ----------
COLOR_WORDS = r"(?:red|blue|green|yellow|orange|purple|pink|teal|cyan|indigo|violet|gr[ae]y|black|white|slate|zinc|stone|sky|lime|emerald|rose|amber|fuchsia|navy|crimson|maroon|brown|gold|silver|mint|lavender|beige|dark|light)"
ROLE_WORDS = r"(?:text|foreground|fg|bg|background|surface|border|divider|separator|ring|focus|accent|primary|secondary|tertiary|muted|error|danger|success|warning|info|destructive|link|interactive|brand|card|popover|overlay|disabled|placeholder|hover|pressed|active|selected|canvas|input|on-|inverse|elevated|shadow|scrim|backdrop|highlight|neutral|subtle|strong|positive|negative|critical|caution|notice|chart|sidebar)"
STEP = r"(?:50|100|200|300|400|500|600|700|800|900|950|[1-9]|1[0-2])"

def classify_token(name: str) -> str:
    n = name.lower().lstrip("-")
    n = re.sub(r"^(color|colour|clr|c)-", "", n)
    if n in ("black", "white", "transparent", "current"): return "primitive"
    if re.fullmatch(rf"{COLOR_WORDS}-{STEP}", n) or re.fullmatch(rf"[a-z]+-{STEP}", n) and not re.search(ROLE_WORDS, n):
        return "primitive"      # hue-named ramp step: fine as tier 1
    if re.search(ROLE_WORDS, n):
        # role word present; appearance word glued to it is a smell
        if re.search(rf"(?:^|-){COLOR_WORDS}(?:-|$)", n) and not re.search(r"(?:^|-)(?:neutral|dark|light)(?:-|$)", n):
            return "appearance"
        return "role"
    if re.search(rf"(?:^|-){COLOR_WORDS}(?:-|$)", n):
        return "appearance"
    if re.fullmatch(r"(?:c|col|clr|color|colour)?-?\d+[a-z]?|[a-z]-?\d+", n):
        return "opaque"
    return "other"

TW_UTIL = re.compile(r"\b(?:text|bg|border|ring|fill|stroke|from|to|via|divide|outline|decoration|shadow|accent|caret)-((?:red|blue|green|yellow|orange|purple|pink|teal|cyan|indigo|violet|gray|grey|slate|zinc|stone|sky|lime|emerald|rose|amber|fuchsia|neutral)-(?:50|100|200|300|400|500|600|700|800|900|950))\b")
TW_ARB = re.compile(r"\b(?:text|bg|border|ring|fill|stroke|from|to|via|shadow)-\[(#[0-9a-fA-F]{3,8}|rgba?\([^\]]*\)|oklch\([^\]]*\))\]")
