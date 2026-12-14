"""Annotated contact sheet for color-audit. PIL only."""
import os, collections
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from colorlib import *

FONTS = ["/usr/share/fonts/truetype/sand-box/google/Geist/Geist-VariableFont_wght.ttf",
         "/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf"]
MONO = ["/usr/share/fonts/truetype/sand-box/google/Geist Mono/GeistMono-VariableFont_wght.ttf",
        "/System/Library/Fonts/SFNSMono.ttf", "/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Monaco.ttf", "/Library/Fonts/Courier New.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/TTF/DejaVuSansMono.ttf"]
def font(sz, mono=False):
    for p in (MONO if mono else FONTS):
        if os.path.exists(p):
            try: return ImageFont.truetype(p, sz)
            except Exception: pass
    return ImageFont.load_default()

SEVC = {"HIGH": (220, 38, 38), "MEDIUM": (217, 119, 6), "LOW": (37, 99, 235)}
BG, INK, MUT, LINE = (246, 246, 243), (24, 24, 27), (113, 113, 122), (222, 222, 216)
W = 2400; PAD = 40

def hexrgb(h): return tuple(rgb_of(h))
def text(d, xy, s, sz=18, fill=INK, mono=False, w=None):
    f = font(sz, mono)
    if w:  # crude ellipsis
        while d.textlength(s, font=f) > w and len(s) > 4: s = s[:-2]
        if d.textlength(s, font=f) > w - 1: s += "…"
    d.text(xy, s, font=f, fill=fill)
    return sz + 6

def panel_title(d, x, y, s, sub=""):
    d.text((x, y), s, font=font(22), fill=INK)
    if sub: d.text((x, y + 28), sub, font=font(15), fill=MUT)
    return y + (56 if sub else 36)

def make_sheet(X, findings, path):
    nf = [dict(f, n=i + 1) for i, f in enumerate(findings)]
    CROPH = 1700; scale = 900 / X.img.shape[1]
    top = X.img[:CROPH]; th = int(top.shape[0] * scale)
    img_l = Image.fromarray(top).resize((900, th), Image.LANCZOS)
    img_g = Image.fromarray(top).convert("L").resize((900, th), Image.LANCZOS).convert("RGB")
    rowA = th + 90
    # --- rows B/C heights
    rowB, rowC = 370, 330
    nlist = min(len(nf), 28)
    rowD = 90 + nlist * 26 + 30
    H = 130 + rowA + rowB + rowC + rowD + 40
    sh = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(sh)
    sev = collections.Counter(f["severity"] for f in findings)
    d.text((PAD, 30), "color-audit", font=font(34), fill=INK)
    d.text((PAD, 74), f"{X.target[:110]}", font=font(17, True), fill=MUT)
    x = W - PAD - 560
    for k in ("HIGH", "MEDIUM", "LOW"):
        d.rounded_rectangle((x, 34, x + 170, 76), 10, fill=SEVC[k]); d.text((x + 16, 44), f"{k} {sev[k]}", font=font(20), fill=(255, 255, 255)); x += 186
    y = 130
    # --- A: annotated screenshot + greyscale
    ty = panel_title(d, PAD, y, "Rendered screen, findings marked", f"top {min(CROPH, X.img.shape[0])}px of the full-page capture · numbers match the list below")
    sh.paste(img_l, (PAD, ty)); d.rectangle((PAD - 1, ty - 1, PAD + 900, ty + th), outline=LINE)
    for f in nf:
        for r in f["rects"][:3]:
            x0, y0, w, h = r
            if y0 > CROPH: continue
            bx, by = PAD + x0 * scale, ty + y0 * scale
            d.rectangle((bx - 2, by - 2, bx + w * scale + 2, by + min(h, CROPH - y0) * scale + 2), outline=SEVC[f["severity"]], width=3)
            d.rounded_rectangle((bx - 2, by - 20, bx + 24, by), 5, fill=SEVC[f["severity"]]); d.text((bx + 3, by - 19), str(f["n"]), font=font(15), fill=(255, 255, 255))
    gx = PAD + 900 + 50
    panel_title(d, gx, y, "Greyscale test", "same crop, luminance only: can you still tell what matters?")
    sh.paste(img_g, (gx, ty)); d.rectangle((gx - 1, ty - 1, gx + 900, ty + th), outline=LINE)
    cx = gx + 900 + 30
    # side column: dark screenshot thumbnail
    if X.dimg is not None:
        dw = W - cx - PAD
        if dw > 150:
            dt = Image.fromarray(X.dimg[:CROPH]); dt = dt.resize((dw, int(dt.height * dw / dt.width)), Image.LANCZOS)
            d.text((cx, y), "Dark", font=font(22), fill=INK); sh.paste(dt, (cx, ty))
    y += rowA
    # --- B: proportion + clusters + lightness strips
    p = X.metrics.get("proportion")
    ty = panel_title(d, PAD, y, "60-30-10 (heuristic)", "measured in OKLab clusters, photos excluded")
    if p:
        bw = 600
        for i, (lab, val, tgt) in enumerate((("dominant", p["dominant"], .6), ("secondary", p["secondary"], .3), ("accent", p["accent"], .1))):
            yy = ty + i * 56
            d.text((PAD, yy), lab, font=font(16), fill=MUT)
            d.rectangle((PAD + 110, yy, PAD + 110 + bw, yy + 22), fill=(232, 232, 226))
            d.rectangle((PAD + 110, yy, PAD + 110 + bw * min(1, val), yy + 22), fill=INK if i == 0 else (90, 90, 96) if i == 1 else (37, 99, 235))
            tx = PAD + 110 + bw * tgt; d.line((tx, yy - 5, tx, yy + 27), fill=(220, 38, 38), width=3)
            d.text((PAD + 110 + bw + 14, yy), f"{val*100:.0f}%  (target {tgt*100:.0f})", font=font(16, True), fill=INK)
    cl = sorted(X.stats["clusters"], key=lambda c: -c["share"])[:8] if X.stats else []
    xx = PAD
    for c in cl:
        d.rectangle((xx, ty + 190, xx + 90, ty + 240), fill=hexrgb(c["hex"]), outline=LINE)
        d.text((xx, ty + 246), c["hex"], font=font(13, True), fill=INK); d.text((xx, ty + 264), f'{c["share"]*100:.1f}%', font=font(13), fill=MUT); xx += 104
    # lightness strips
    lx = 1020
    d.text((lx, y), "Perceived lightness", font=font(22), fill=INK)
    d.text((lx, y + 28), "same colors ordered by HSL lightness (top) vs OKLab lightness (bottom): trust your eyes", font=font(15), fill=MUT)
    items = X.lightness_items or []
    if not items and cl: items = [(c["hex"], (c["L"], c["C"], c["H"]), hsl_l(rgb_of(c["hex"])), None) for c in cl if c["C"] > 0.05]
    items = items[:12]
    if items:
        n = len(items); sw = min(110, 1340 // n)
        for row, key in enumerate((lambda t: t[2], lambda t: t[1][0])):
            for i, it in enumerate(sorted(items, key=key)):
                d.rectangle((lx + i * sw, y + 66 + row * 78, lx + i * sw + sw - 4, y + 66 + row * 78 + 56), fill=hexrgb(it[0]))
                d.text((lx + i * sw + 3, y + 66 + row * 78 + 58), f"{(it[2] if row == 0 else it[1][0]):.2f}", font=font(12, True), fill=MUT)
    # tint suggestions
    ty2 = y + 240
    brand = X.brand_for_tint
    if brand and brand[1] >= 0.08:
        d.text((lx, ty2), f"Tint toward brand hue H{brand[2]:.0f}: grey → tinted", font=font(16), fill=INK)
        for i, L in enumerate((0.96, 0.9, 0.78, 0.62, 0.46, 0.32, 0.2, 0.15)):
            g = hex_of(oklch_to_rgb_in_gamut(L, 0.0, 0)); t = hex_of(oklch_to_rgb_in_gamut(L, 0.012, brand[2]))
            d.rectangle((lx + i * 82, ty2 + 28, lx + i * 82 + 38, ty2 + 66), fill=hexrgb(g), outline=LINE)
            d.rectangle((lx + i * 82 + 40, ty2 + 28, lx + i * 82 + 78, ty2 + 66), fill=hexrgb(t), outline=LINE)
    y += rowB
    # --- C: in place crops + shadow tint demo
    ty = panel_title(d, PAD, y, "Judged in place", "brand color as it renders (crop) next to the flat swatch, with the surface it sits on")
    rows = sorted(X.in_place, key=lambda r: r[1])[:5] if X.in_place else []
    xx = PAD
    if rows:
        for e, ratio, dE, surf, rend in rows:
            r = e["rect"]; cx0, cy0 = r["x"] + r["w"] / 2, r["y"] + r["h"] / 2
            x0, y0 = int(max(0, cx0 - 150)), int(max(0, cy0 - 70)); x1, y1 = int(min(X.img.shape[1], x0 + 300)), int(min(X.img.shape[0], y0 + 140))
            crop = Image.fromarray(X.img[y0:y1, x0:x1])
            sh.paste(crop, (xx, ty)); d.rectangle((xx, ty, xx + crop.width, ty + crop.height), outline=LINE)
            b = hexrgb(rend)
            d.rectangle((xx, ty + 160, xx + 60, ty + 200), fill=b); d.rectangle((xx + 64, ty + 160, xx + 124, ty + 200), fill=hexrgb(surf))
            d.text((xx, ty + 206), f"{rend} on {surf}", font=font(13, True), fill=INK); d.text((xx, ty + 224), f"{ratio:.2f}:1", font=font(13), fill=(220, 38, 38) if ratio < 3 else MUT)
            xx += 324
    else:
        d.text((PAD, ty), "no brand-colored interactive fill found to crop", font=font(16), fill=MUT)
    # shadow demo
    sx = 1500
    d.text((sx, y), "Shadow tint (same alpha)", font=font(22), fill=INK)
    for i, (lab, col) in enumerate((("black", (0, 0, 0)), ("tinted", tuple(int(v) for v in oklch_to_rgb_in_gamut(0.25, 0.05, (brand or (0, 0, 250))[2]))))):
        bx = sx + i * 360; layer = Image.new("RGBA", (W, 330), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        ld.rounded_rectangle((bx + 20, 100, bx + 300, 250), 18, fill=col + (70,))
        from PIL import ImageFilter
        layer = layer.filter(ImageFilter.GaussianBlur(18)); sh.paste(layer, (0, y + 10), layer)
        d.rounded_rectangle((bx + 20, y + 90, bx + 300, y + 230), 18, fill=tuple(int(v) for v in (oklch_to_rgb_in_gamut(0.97, 0.02, brand[2]) if brand else [250, 250, 250])), outline=LINE)
        d.text((bx + 40, y + 105), lab, font=font(18), fill=INK)
    y += rowC
    # --- D: findings list
    ty = panel_title(d, PAD, y, "Findings", f'{len(findings)} total · verdict {"Block" if sev["HIGH"] else "Approve"} · report.md has the full table')
    for i, f in enumerate(nf[:nlist]):
        yy = ty + i * 26
        d.rounded_rectangle((PAD, yy, PAD + 30, yy + 21), 5, fill=SEVC[f["severity"]]); d.text((PAD + 6, yy + 1), str(f["n"]), font=font(14), fill=(255, 255, 255))
        d.text((PAD + 44, yy), f'{f["check"]:<10}', font=font(15, True), fill=MUT)
        d.text((PAD + 190, yy), f["title"][:120], font=font(16), fill=INK)
        d.text((1500, yy), (f["before"] or "")[:75], font=font(14, True), fill=MUT)
    if len(nf) > nlist: d.text((PAD, ty + nlist * 26), f"+{len(nf)-nlist} more in report.md", font=font(15), fill=MUT)
    sh.crop((0, 0, W, ty + min(len(nf), nlist + 1) * 26 + 40)).save(path)
