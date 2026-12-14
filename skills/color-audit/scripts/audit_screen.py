#!/usr/bin/env python3
"""color-audit: audit the RENDERED screen against Isaac's "Color for Designers" checklist.

  audit_screen.py <url | file.html | screenshot.png> [--out DIR] [--width 1440] [--height 900]
                  [--no-dark] [--no-states] [--src DIR]

Writes in --out: report.md, findings.json, sheet.png, light.png, dark.png (if any), grey.png.
Image input runs the pixel checks only; everything that needs the DOM is listed as "Not verified".
"""
import sys, os, re, json, argparse, math, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from colorlib import *
import scale as scalelib

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = next((p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser") if os.path.exists(p)), None)
MAX_H = 7000
SEV = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}

# ----------------------------------------------------------------- capture
def capture(target, scheme, width, height, out, tag, probe=False, force_dark_class=False):
    from playwright.sync_api import sync_playwright
    js = open(os.path.join(HERE, "dom_probe.js")).read()
    url = target if re.match(r"^https?://", target) else "file://" + os.path.abspath(target)
    with sync_playwright() as p:
        kw = dict(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        if CHROME: kw["executable_path"] = CHROME
        br = p.chromium.launch(**kw)
        ctx = br.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, device_scale_factor=1,
                             user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36")
        page = ctx.new_page()
        try: page.goto(url, wait_until="load", timeout=45000)
        except Exception as e: print("goto warn:", e)
        try: page.wait_for_load_state("networkidle", timeout=6000)
        except Exception: pass
        if force_dark_class:
            page.evaluate("""()=>{const r=document.documentElement;r.classList.add('dark');r.classList.remove('light');
                r.setAttribute('data-theme','dark');r.setAttribute('data-mode','dark');r.style.colorScheme='dark'}""")
            page.wait_for_timeout(400)
        # trigger lazy content, then back to top
        H = page.evaluate("document.documentElement.scrollHeight")
        for y in range(0, min(H, MAX_H), height // 2):
            page.evaluate(f"window.scrollTo(0,{y})"); page.wait_for_timeout(90)
        page.evaluate("window.scrollTo(0,0)"); page.wait_for_timeout(500)
        # kill cookie-banner-ish fixed overlays? no: report what is rendered.
        dom = page.evaluate(js)
        h = min(dom["scroll"]["h"], MAX_H)
        png = os.path.join(out, f"{tag}.png")
        page.screenshot(path=png, full_page=True, clip=None) if dom["scroll"]["h"] <= MAX_H else page.screenshot(path=png, clip={"x": 0, "y": 0, "width": width, "height": MAX_H}, full_page=True)
        states = probe_states(page, dom) if probe else None
        br.close()
    return dom, png, states

SIG = ['color', 'backgroundColor', 'borderTopColor', 'borderTopWidth', 'outlineStyle', 'outlineColor', 'outlineWidth', 'boxShadow',
       'textDecorationLine', 'opacity', 'transform', 'filter', 'fontWeight', 'borderBottomWidth', 'borderBottomColor', 'backgroundImage']

def probe_states(page, dom):
    """Hover / pressed / keyboard focus on a sample of real interactive elements; compare computed styles."""
    els = [e for e in dom["elements"] if e["interactive"] and not e["disabled"] and e["inputType"] not in ("hidden",)]
    ids = [e["id"] for e in els[:250]]
    getsig = "(id)=>{const el=document.querySelector(`[data-ca-id=\"${id}\"]`);return el?window.__caSigTree(el):null}"
    base = {i: page.evaluate(getsig, i) for i in ids}
    # sample by visual signature, buttons first
    seen, sample = set(), []
    order = sorted(els, key=lambda e: (0 if e["tag"] == "button" or e["role"] == "button" else 1 if e["tag"] == "a" else 2))
    for e in order:
        key = (e["tag"], e["role"], tuple(e["fg"]), tuple(e["bgOwn"]), tuple(e["borderColor"]))
        if key in seen or e["id"] not in base: continue
        if not (e["hasText"] or e["hasIconChild"] or e["tag"] in ("input", "select", "textarea")): continue
        seen.add(key); sample.append(e)
        if len(sample) >= 10: break
    res = {}
    def diff(a, b):   # a, b = signature lists for the element and its first descendants
        if not a or not b: return []
        ch = set()
        for x, y in zip(a, b):
            ch |= {k for k in SIG if x[k] != y[k]}
        return sorted(ch, key=SIG.index)
    for e in sample:
        r = {"sel": e["sel"], "text": e["text"], "rect": e["rect"], "hover": [], "active": [], "tag": e["tag"], "probed": False}
        try:
            loc = page.locator(f'[data-ca-id="{e["id"]}"]').first
            loc.scroll_into_view_if_needed(timeout=1500)
            bb = loc.bounding_box()
            if not bb: res[e["id"]] = r; continue
            cx, cy = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
            top = page.evaluate("([x,y,id])=>{const t=document.elementFromPoint(x,y);const el=document.querySelector(`[data-ca-id=\"${id}\"]`);return !!(t&&el&&(el===t||el.contains(t)||t.contains(el)))}", [cx, cy, e["id"]])
            if not top: res[e["id"]] = r; continue
            page.mouse.move(2, 2); page.wait_for_timeout(120)
            b0 = page.evaluate(getsig, e["id"])
            page.mouse.move(cx, cy); page.wait_for_timeout(380)
            r["hover"] = diff(b0, page.evaluate(getsig, e["id"]))
            page.mouse.down(); page.wait_for_timeout(260)
            r["active"] = [k for k in diff(b0, page.evaluate(getsig, e["id"])) if k not in r["hover"]] or [k for k in diff(b0, page.evaluate(getsig, e["id"]))]
            page.mouse.move(2, 2); page.mouse.up(); page.wait_for_timeout(150)
            r["probed"] = True
        except Exception as ex:
            r["err"] = str(ex)[:80]
        res[e["id"]] = r
    # keyboard focus: Tab through the first 14 focusables
    focus = []
    try:
        page.evaluate("window.scrollTo(0,0); document.activeElement && document.activeElement.blur()")
        page.mouse.move(2, 2)
        for _ in range(14):
            page.keyboard.press("Tab"); page.wait_for_timeout(260)
            fid = page.evaluate("()=>{const a=document.activeElement;return a&&a.getAttribute?a.getAttribute('data-ca-id'):null}")
            if fid is None or int(fid) not in base: continue
            fid = int(fid); cur = page.evaluate(getsig, fid); d = diff(base[fid], cur)
            cur = cur[0] if cur else None
            e = next((x for x in els if x["id"] == fid), None)
            ua_only = bool(cur and cur["outlineStyle"] == "auto" and set(d) <= {"outlineStyle", "outlineColor", "outlineWidth"})
            focus.append({"id": fid, "sel": e["sel"] if e else "", "text": e["text"] if e else "", "rect": e["rect"] if e else None, "changed": d, "uaOnly": ua_only,
                          "visible": bool(d) and cur["outlineStyle"] != "none" or bool(set(d) - {"outlineStyle", "outlineColor", "outlineWidth"})})
    except Exception as ex:
        focus.append({"err": str(ex)[:80]})
    return {"elements": res, "focus": focus}

# ----------------------------------------------------------------- pixels
def load_img(path):
    return np.asarray(Image.open(path).convert("RGB"))

PHOTO_TAGS = {"img", "video", "canvas", "picture", "iframe"}
def photo_mask(shape, dom):
    m = np.ones(shape[:2], bool)
    if not dom: return m, 0.0
    for e in dom["elements"]:
        if e["tag"] in PHOTO_TAGS or "url(" in (e.get("bgImage") or ""):
            r = e["rect"]; x0, y0 = max(0, int(r["x"])), max(0, int(r["y"]))
            m[y0:int(r["y"] + r["h"]) + 1, x0:int(r["x"] + r["w"]) + 1] = False
    return m, 1 - m.mean()

def pixel_stats(img, mask, k=10, stride=4):
    sub = img[::stride, ::stride][mask[::stride, ::stride]]
    if len(sub) == 0: return None
    lab = rgb_to_oklab(sub.astype(float)); lch_ = oklab_to_oklch(lab)
    rng = np.random.default_rng(3); idx = rng.choice(len(lab), min(40000, len(lab)), replace=False)
    cent, _ = kmeans(lab[idx], k=k)
    lab_c = lab
    lbl = np.empty(len(lab), int)
    for s in range(0, len(lab), 200000):
        lbl[s:s + 200000] = ((lab[s:s + 200000, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
    # merge near-identical clusters (dE < 0.05)
    shares = np.bincount(lbl, minlength=len(cent)) / len(lbl)
    groups = []
    for i in np.argsort(-shares):
        if shares[i] < 0.0005: continue
        for g in groups:
            if np.linalg.norm(cent[g["i"]] - cent[i]) < 0.05:
                g["share"] += shares[i]; g["members"].append(i); break
        else: groups.append({"i": i, "share": shares[i], "members": [i]})
    clusters = []
    for g in groups:
        # representative = most common actual color in the cluster
        m = np.isin(lbl, g["members"]); sel = sub[m]
        rep = mode_color(sel.reshape(-1, 1, 3))
        L, C, H = lch(rep.astype(float))
        clusters.append({"hex": hex_of(rep), "share": float(g["share"]), "L": L, "C": C, "H": H})
    C = lch_[:, 1]
    st = {"neutral": float((C < 0.03).mean()), "tinted": float(((C >= 0.03) & (C < 0.08)).mean()), "saturated": float((C >= 0.08).mean()), "vivid": float((C >= 0.14).mean()),
          "clusters": clusters, "n": int(len(lab))}
    st["vivid_mask_sub"] = None
    return st

def vivid_inside_interactive(img, dom, mask, stride=2):
    """share of vivid (C>=.14) pixels that lie inside interactive element rects."""
    sub = img[::stride, ::stride]; m = mask[::stride, ::stride]
    lab = rgb_to_oklab(sub.astype(float)); C = np.hypot(lab[..., 1], lab[..., 2])
    vivid = (C >= 0.14) & m
    tot = vivid.sum()
    if tot == 0: return None, 0
    inside = np.zeros_like(vivid)
    for e in dom["elements"]:
        if e["interactive"] or e["insideInteractive"]:
            r = e["rect"]
            inside[max(0, int(r["y"] / stride)):int((r["y"] + r["h"]) / stride) + 1, max(0, int(r["x"] / stride)):int((r["x"] + r["w"]) / stride) + 1] = True
    return float((vivid & inside).sum() / tot), int(tot * stride * stride)

def mode_color(patch):
    if patch.size == 0: return None
    flat = patch.reshape(-1, 3); q = flat // 8
    key = q[:, 0].astype(int) * 1024 + q[:, 1] * 32 + q[:, 2]
    vals, cnt = np.unique(key, return_counts=True)
    best = vals[cnt.argmax()]
    return np.rint(flat[key == best].mean(0)).astype(float)

def ring_color(img, r, pad=8):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = int(r["x"]), int(r["y"]), int(r["x"] + r["w"]), int(r["y"] + r["h"])
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    m = np.ones((Y1 - Y0, X1 - X0), bool); m[max(0, y0 - Y0):y1 - Y0, max(0, x0 - X0):x1 - X0] = False
    return mode_color(img[Y0:Y1, X0:X1][m])

def crop_mode(img, r, avoid=None):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(0, int(r["x"])), max(0, int(r["y"])), min(W, int(r["x"] + r["w"])), min(H, int(r["y"] + r["h"]))
    if x1 <= x0 or y1 <= y0: return None
    patch = img[y0:y1, x0:x1]
    if avoid is not None:   # when sampling a background behind text, ignore pixels that are the text color
        keep = np.abs(patch.astype(int) - np.array(avoid, int)).sum(-1) > 24
        if keep.sum() > 0.1 * keep.size: return mode_color(patch[keep].reshape(-1, 1, 3))
    return mode_color(patch)

# ----------------------------------------------------------------- helpers
def F(check, sev, title, locs, before, after, why, rects=None, article=""):
    return {"check": check, "severity": sev, "title": title, "locations": locs, "before": before, "after": after, "why": why, "rects": rects or [], "article": article}

def zone(H): 
    if H >= 352 or 12 <= H <= 36: return "red"
    if 120 <= H <= 168: return "green"
    return None

def chroma_ok(rgb, thr): return lch(rgb)[1] >= thr
def rgbh(c): return hex_of(c[:3])
STATUS_RE = re.compile(r"error|danger|invalid|fail|destruct|delet|remov|alert|warn|critical|negative|declin|cancel|reject|success|valid|positive|complet|done|saved|verified|approv|pass|online|available|paid|check|offline|overdue|refund|loss|gain|profit|up\b|down\b|trend|delta|change", re.I)

def short(e):
    return f'{e["sel"]}' + (f' “{e["text"][:28]}”' if e["text"] else "")

def rect_of(e): 
    r = e["rect"]; return [r["x"], r["y"], r["w"], r["h"]]

def flat_color(e):  # element's own filled color if opaque-ish
    b = e["bgOwn"]; return b[:3] if b[3] >= 0.9 else None

def text_fg(e):
    fg = e["fg"]; bg = e["bgEff"]
    return [fg[i] * fg[3] + bg[i] * (1 - fg[3]) for i in range(3)] if fg[3] < 1 else fg[:3]

BRAND_OVERRIDE = None
def brand_from_dom(dom):
    """Dominant 'clickable' color: filled interactive bg, else interactive text color. --brand overrides."""
    if BRAND_OVERRIDE: return collections.Counter({tuple(rgb_of(BRAND_OVERRIDE)): 1})
    body = collections.Counter(tuple(int(x) for x in e["fg"][:3]) for e in dom["elements"] if e["hasText"] and not e["interactive"] and not e["insideInteractive"] and e["tag"] not in TEXT_TAGS_SKIP)
    default_text = [c for c, n in body.most_common(2)]   # links that merely use the body/heading color are not a "clickable color"
    c = collections.Counter()
    for e in dom["elements"]:
        if not e["interactive"] or e["tag"] in ("input", "select", "textarea"): continue
        b = flat_color(e)
        if b and chroma_ok(b, 0.07): c[tuple(int(x) for x in b)] += 3
        elif e["hasText"] and e["fg"][3] > 0.5 and chroma_ok(e["fg"], 0.07) and not any(deltaE(e["fg"][:3], d) < 0.03 for d in default_text): c[tuple(int(x) for x in e["fg"][:3])] += 1
    return c

# ----------------------------------------------------------------- checks
# Each check returns findings; anything it could not run goes to X.nv (Not verified).
class Ctx: pass

def check_mute(X):
    s = X.stats; out = []
    if not s: return out
    vivid = s["vivid"]; inside, n = (vivid_inside_interactive(X.img, X.dom, X.mask) if X.dom else (None, 0))
    X.metrics["vivid_share"] = vivid; X.metrics["vivid_inside_interactive"] = inside
    if vivid >= 0.15:
        sev = "MEDIUM" if vivid >= 0.25 else "LOW"
        where = f"; only {inside*100:.0f}% of that sits on clickable elements" if inside is not None else ""
        out.append(F("MUTE", sev, "Bright color covers a large part of the screen",
                     [f"{vivid*100:.0f}% of non-photo pixels have OKLCH chroma ≥ 0.14{where}"],
                     f"{vivid*100:.0f}% vivid", "≤ ~10% vivid, bright reserved for the main action / alerts",
                     "Big areas of saturated color tire the eye and stop the one thing that needs attention from standing out. Mute the large surfaces (lower chroma, keep hue) and keep full chroma for the primary button.",
                     article="Mute most of your colors"))
    elif inside is not None and vivid > 0.02 and inside < 0.25:
        out.append(F("MUTE", "LOW", "Bright color is used as decoration, not for attention",
                     [f"vivid pixels are {vivid*100:.0f}% of the screen but only {inside*100:.0f}% of them sit on clickable elements"],
                     "vivid on non-interactive blocks", "vivid only on the main action",
                     "Brightness should point at what to do next. Here most of it is background decoration.", article="Mute most of your colors"))
    return out

def check_greyscale(X):
    out = []; s = X.stats
    if X.img is not None:
        g = Image.fromarray(X.img).convert("L"); g.save(os.path.join(X.out, "grey.png")); X.grey = g
    if s:
        big = [c for c in s["clusters"] if c["share"] >= 0.01]
        if len(big) >= 3:
            rng = max(c["L"] for c in big) - min(c["L"] for c in big)
            X.metrics["tonal_range"] = rng
            if rng < 0.30:
                out.append(F("GREY", "MEDIUM", "Everything blends into the same few greys",
                             [f"main colors (≥1% area) span only ΔL {rng:.2f} in OKLab: " + ", ".join(f'{c["hex"]} L{c["L"]:.2f}' for c in big[:6])],
                             f"tonal range {rng:.2f}", "≥ 0.5 between the lightest and darkest big surface/text",
                             "In greyscale nothing separates from anything else. The hierarchy leans on hue instead of contrast.", article="Do the greyscale test"))
        fam = [c for c in s["clusters"] if c["C"] >= 0.08 and c["share"] >= 0.005]
        pairs = [(a, b) for i, a in enumerate(fam) for b in fam[i + 1:] if hue_diff(a["H"], b["H"]) >= 50 and abs(a["L"] - b["L"]) < 0.05]
        if pairs:
            a, b = pairs[0]
            out.append(F("GREY", "LOW", "Different hues sit at the same grey",
                         [f'{a["hex"]} (H{a["H"]:.0f}) and {b["hex"]} (H{b["H"]:.0f}) both at L≈{a["L"]:.2f}' + (f" (+{len(pairs)-1} more pairs)" if len(pairs) > 1 else "")],
                         "same lightness, different hue", "different lightness, so the roles still differ without hue",
                         "In greyscale these read as one color. If they mean different things (error vs success vs brand), that meaning is carried by hue alone.", article="Do the greyscale test"))
    if not X.dom: X.nv.append("GREY: CTA/element-level greyscale ratios need the DOM (URL input)"); return out
    ctas = [e for e in X.dom["elements"] if e["interactive"] and e["tag"] not in ("input", "select", "textarea") and flat_color(e) and chroma_ok(flat_color(e), 0.08) and e["rect"]["w"] * e["rect"]["h"] >= 1500]
    ctas.sort(key=lambda e: -e["rect"]["w"] * e["rect"]["h"])
    rows = []
    for e in ctas[:4]:
        ring = ring_color(X.img, e["rect"]); fill = flat_color(e)
        if ring is None: continue
        ratio = contrast(fill, ring); rows.append((e, ratio, hex_of(fill), hex_of(ring)))
    X.metrics["cta_grey"] = [{"sel": short(e), "ratio": round(r, 2), "fill": f, "surround": s_} for e, r, f, s_ in rows]
    bad = [r for r in rows if r[1] < 3.0]
    if bad:
        out.append(F("GREY", "MEDIUM", "Main button barely separates from its surroundings in greyscale",
                     [f'{short(e)}: fill {f} on {s_} = {r:.2f}:1 (luminance only)' for e, r, f, s_ in bad[:4]],
                     f"{min(r for _, r, _, _ in bad):.2f}:1", "≥ 3:1 luminance against what surrounds it",
                     "Without hue, this is the action that gets lost. Darken or lighten the fill (keep its hue), or lift the surround.", rects=[rect_of(e) for e, *_ in bad[:4]], article="Do the greyscale test"))
    elif not rows:
        X.nv.append("GREY: no filled primary-style button found to measure")
    return out

def check_proportion_brand(X):
    out = []; s = X.stats
    if not s: return out
    cl = sorted(s["clusters"], key=lambda c: -c["share"])
    dom = cl[0]["share"]; acc = s["saturated"]; sec = max(0.0, 1 - dom - acc)
    X.metrics["proportion"] = {"dominant": dom, "secondary": sec, "accent": acc}
    off = []
    if dom < 0.45: off.append(f"dominant color is only {dom*100:.0f}% (a flat, busy screen)")
    if dom > 0.85: off.append(f"dominant color is {dom*100:.0f}% (nothing else carries the layout)")
    if acc > 0.25: off.append(f"saturated colors cover {acc*100:.0f}% (accent should be ≈10%)")
    if off:
        out.append(F("PROP", "LOW", "Screen is far from 60-30-10 (heuristic)",
                     [f"dominant {dom*100:.0f}% · secondary {sec*100:.0f}% · accent {acc*100:.0f}% (target 60 / 30 / 10)"] + off,
                     f"{dom*100:.0f}/{sec*100:.0f}/{acc*100:.0f}", "≈ 60 / 30 / 10",
                     "A starting point when a design feels too flat or too busy, not a hard rule. Photos are excluded from the measurement.", article="Use the 60-30-10 split"))
    # one brand color: hue families among saturated clusters
    sat = [c for c in cl if c["C"] >= 0.06 and c["share"] >= 0.004]
    fams = []
    for c in sorted(sat, key=lambda c: -c["share"]):
        for f in fams:
            if hue_diff(f["H"], c["H"]) < 32: f["share"] += c["share"]; f["hex"].append(c["hex"]); break
        else: fams.append({"H": c["H"], "share": c["share"], "hex": [c["hex"]]})
    tot = sum(f["share"] for f in fams) or 1
    fams = [f for f in fams if f["share"] / tot >= 0.10]
    X.metrics["hue_families"] = [{"H": round(f["H"]), "share": round(f["share"], 3), "hex": f["hex"][:3]} for f in fams]
    if X.dom:   # small accents never reach 10% of saturated pixels: add hue families from filled / text elements
        dh = collections.Counter()
        for e in X.dom["elements"]:
            if STATUS_RE.search(e["ctx"] + " " + e["text"] + " " + e["cls"]): continue
            for c in ([flat_color(e)] if flat_color(e) and e["rect"]["w"] * e["rect"]["h"] >= 600 else []) + ([e["fg"][:3]] if e["hasText"] and e["fg"][3] > 0.5 and e["tag"] not in TEXT_TAGS_SKIP else []):
                l_, c_, h_ = lch(c)
                if c_ >= 0.10: dh[round(h_ / 30) * 30 % 360] += 1
        dfam = [h for h, n in dh.items() if n >= 2]
        merged = list(fams)
        for h in dfam:
            if all(hue_diff(f["H"], h) >= 32 for f in merged): merged.append({"H": float(h), "share": 0.0, "hex": [f"H{h}"]})
        X.metrics["dom_hue_families"] = sorted(dfam)
        fams = merged
    if len(fams) >= 3:
        sev = "MEDIUM" if len(fams) >= 4 else "LOW"
        out.append(F("BRAND", sev, f"{len(fams)} competing hue families (expected one brand color + neutrals)",
                     ["hues: " + ", ".join((f'H{f["H"]:.0f} {f["hex"][0]}' if f["share"] else f'H{f["H"]:.0f}') + (f' ({f["share"]*100:.1f}%)' if f["share"] else " (small, on filled/text elements)") for f in fams)],
                     f"{len(fams)} hues", "1 brand hue + neutrals (+ status hues, used only for status)",
                     "More than one strong hue makes every color compete. Pick the brand hue; recolor the rest to neutrals or tie them to a status role.", article="One brand color, lots of neutrals"))
    elif not fams:
        X.metrics["note_no_brand"] = True
    return out

TEXT_TAGS_SKIP = {"svg", "canvas", "img", "video", "option"}
def contrast_rows(dom, img, label):
    rows = {}
    for e in dom["elements"]:
        if not e["hasText"] or e["disabled"] or e["tag"] in TEXT_TAGS_SKIP or e["fg"][3] < 0.05: continue
        if e["fontSize"] < 6: continue
        bg = e["bgEff"]; sampled = False
        if e["bgUnknown"] and img is not None:
            m = crop_mode(img, e["rect"], avoid=e["fg"][:3])
            if m is not None: bg = [float(x) for x in m]; sampled = True
        fg = text_fg(e) if not sampled else [e["fg"][i] * e["fg"][3] + bg[i] * (1 - e["fg"][3]) for i in range(3)]
        ratio = contrast(fg, bg)
        if ratio < 1.05:
            rows.setdefault("__same__", []).append(short(e)); continue
        large = e["fontSize"] >= 24 or (e["fontSize"] >= 18.66 and e["fontWeight"] >= 700)
        need = 3.0 if large else 4.5
        key = (hex_of(fg), hex_of(bg), need)
        r = rows.setdefault(key, {"ratio": ratio, "need": need, "n": 0, "ex": [], "rects": [], "sampled": sampled, "fg": fg, "bg": bg})
        r["n"] += 1
        if len(r["ex"]) < 3: r["ex"].append(short(e))
        if len(r["rects"]) < 4: r["rects"].append(rect_of(e))
    return rows

def check_contrast(X):
    out = []
    if not X.dom: X.nv.append("CONTRAST: needs the DOM (URL input)"); return out
    pairs = {}   # (fg,bg,need) -> merged row across modes
    for mode, dom, img in (("light", X.dom, X.img), ("dark", X.ddom if not X.dark_is_default else None, X.dimg)):
        if dom is None: continue
        rows = contrast_rows(dom, img, mode)
        same = rows.pop("__same__", [])
        if same: X.nv.append(f"CONTRAST ({mode}): {len(same)} text element(s) measure 1:1 against their background (gradient-clip text or a pre-animation state?), check by eye: " + ", ".join(same[:3]))
        bad = [(k, v) for k, v in rows.items() if v["ratio"] < v["need"]]
        total = sum(v["n"] for v in rows.values()); fails = sum(v["n"] for _, v in bad)
        X.metrics[f"contrast_{mode}"] = {"text_elements": total, "failing": fails, "pairs": len(bad)}
        for k, v in bad:
            m = pairs.setdefault(k, {"v": v, "modes": [], "n": 0, "ex": [], "rects": []})
            m["modes"].append(mode); m["n"] += v["n"]; m["ex"] += v["ex"][:2]
            if mode == "light": m["rects"] += v["rects"]
    groups = {"HIGH": [], "MEDIUM": []}
    for (fg, bg, need), m in sorted(pairs.items(), key=lambda kv: kv[1]["v"]["ratio"]):
        v = m["v"]; sev = "HIGH" if v["ratio"] < 3.0 or v["n"] >= 5 else "MEDIUM"
        groups[sev].append((fg, bg, need, m))
    for sev, lst in groups.items():
        if not lst: continue
        locs, rects = [], []
        for fg, bg, need, m in lst[:10]:
            v = m["v"]; fix = fix_contrast_L(v["fg"], v["bg"], need)
            modes = "+".join(m["modes"])
            locs.append(f'{fg} on {bg} = {v["ratio"]:.2f}:1 (needs {need}) [{modes.replace("light", "default")}] → {fix or "n/a"} · ' + ", ".join(m["ex"][:2]) + (f" +{m['n']-2} more" if m["n"] > 2 else ""))
            rects += m["rects"][:2]
        out.append(F("CONTRAST", sev, f"{len(lst)} text/background pair(s) below the contrast minimum",
                     locs, "measured ratio per pair (listed)", "≥ 4.5:1 body text, ≥ 3:1 large text — change lightness only, hue stays",
                     "Measured on the background actually rendered behind the text (sampled from pixels when it is an image or gradient). Reported, not repainted: this is a design decision.",
                     rects=rects[:8], article="Check your contrast"))
    return out

def check_status(X):
    out = []
    if not X.dom: X.nv.append("STATUS: needs the DOM"); return out
    brand = brand_from_dom(X.dom); X.brand = None
    if brand:
        b = max(brand, key=brand.get); X.brand = list(b); X.brand_lch = lch(list(b))
    brand_zone = zone(X.brand_lch[2]) if X.brand else None
    abuse = collections.defaultdict(list)
    for e in X.dom["elements"]:
        cands = []
        if e["hasText"] and e["fg"][3] > 0.5 and not e["tag"] in TEXT_TAGS_SKIP: cands.append(("text", e["fg"][:3]))
        fc = flat_color(e)
        if fc and e["rect"]["w"] * e["rect"]["h"] >= 600: cands.append(("fill", fc))
        if e["tag"] == "svg" and e["fill"] and e["fill"][3] > 0: cands.append(("icon", e["fill"][:3]))
        for kind, c in cands:
            L, C, H = lch(c)
            if C < 0.09: continue
            z = zone(H)
            if not z: continue
            if STATUS_RE.search(e["ctx"] + " " + e["text"] + " " + e["cls"] + " " + e.get("role", "")): continue
            if (e["interactive"] or e["insideInteractive"]) and z == brand_zone: continue
            abuse[z].append((e, kind, hex_of(c)))
    for z, lst in abuse.items():
        sev = "MEDIUM" if len(lst) >= 3 else "LOW"
        out.append(F("STATUS", sev, f"{z.capitalize()} used where nothing is an {'error' if z=='red' else 'success'}",
                     [f'{short(e)} ({k} {h})' for e, k, h in lst[:5]] + ([f"+{len(lst)-5} more"] if len(lst) > 5 else []),
                     f"{z} on {len(lst)} non-status elements", f"keep {z} for {'errors' if z=='red' else 'success'} only; use brand/neutral here",
                     "Users learn red = problem and green = ok. Decorative use dilutes both and makes real status easy to miss.",
                     rects=[rect_of(e) for e, _, _ in lst[:6]], article="Keep red for errors, green for success"))
    if brand_zone:
        out.append(F("STATUS", "LOW", f"Brand hue sits in the {brand_zone} status zone",
                     [f"brand ≈ {hex_of(X.brand)} (H{X.brand_lch[2]:.0f})"], "brand and status share a hue", "status shown with icon + text, not hue alone",
                     "Because the brand is already this hue, error/success cannot rely on it. Make sure they always carry an icon and a message.", article="Keep red for errors, green for success"))
    return out

def check_click(X):
    out = []
    if not X.dom: X.nv.append("CLICK: needs the DOM"); return out
    inter = [e for e in X.dom["elements"] if e["interactive"] and e["tag"] not in ("input", "select", "textarea")]
    hues = collections.Counter()
    for e in inter:
        b = flat_color(e); c = b if b and chroma_ok(b, 0.07) else (e["fg"][:3] if e["hasText"] and chroma_ok(e["fg"], 0.07) else None)
        if c: hues[round(lch(c)[2] / 30) * 30 % 360] += 1
    X.metrics["click_hues"] = dict(hues)
    out_rows = []
    if X.brand:
        bL, bC, bH = X.brand_lch
        for e in X.dom["elements"]:
            if e["interactive"] or e["insideInteractive"] or e["pointer"]: continue
            cs = []
            if e["hasText"] and e["tag"] not in TEXT_TAGS_SKIP: cs.append(("text", e["fg"][:3]))
            if e["tag"] == "svg" and e["fill"] and e["fill"][3] > 0 and e["rect"]["w"] < 80: cs.append(("icon", e["fill"][:3]))
            fc = flat_color(e)
            if fc and e["rect"]["w"] * e["rect"]["h"] <= 20000: cs.append(("fill", fc))
            for kind, c in cs:
                L, C, H = lch(c)
                if C >= 0.07 and hue_diff(H, bH) <= 15:
                    out_rows.append((e, kind, hex_of(c))); break
    if out_rows:
        out.append(F("CLICK", "MEDIUM" if len(out_rows) >= 3 else "LOW", "The clickable color is also used on things that are not clickable",
                     [f'{short(e)} ({k} {h})' for e, k, h in out_rows[:6]] + ([f"+{len(out_rows)-6} more"] if len(out_rows) > 6 else []),
                     f"clickable hue {hex_of(X.brand)} on {len(out_rows)} static elements", "clickable hue only on clickable things; decorative headings/icons in neutral or another step",
                     "If blue means 'click me', a blue heading or icon teaches people to click things that do nothing.",
                     rects=[rect_of(e) for e, _, _ in out_rows[:6]], article="One color for clickable things"))
    if len(hues) >= 3:
        out.append(F("CLICK", "MEDIUM" if len(hues) >= 4 else "LOW", f"Clickable things use {len(hues)} different hues",
                     [f"hue buckets: {dict(hues)}"], f"{len(hues)} hues", "one clickable hue (destructive actions may differ)",
                     "Several interactive hues means no color tells people what is clickable.", article="One color for clickable things"))
    # inline links that look like text
    for e in X.dom["elements"]:
        pass
    return out

def check_states(X):
    out = []
    if not X.dom: X.nv.append("STATES: needs the DOM"); return out
    st = X.states
    cover = X.dom["cover"]
    if st and st["elements"]:
        rows = [v for v in st["elements"].values() if v["probed"]]
        X.metrics["states_probed"] = len(rows)
        nh = [r for r in rows if not r["hover"]]
        rows_btn = [r for r in rows if r["tag"] not in ("input", "textarea", "select")]
        na = [r for r in rows_btn if not r["active"] and not r["hover"]]
        if rows and nh:
            sev = "MEDIUM" if len(nh) >= max(2, len(rows) // 2) else "LOW"
            out.append(F("STATES", sev, "No visible hover state",
                         [f'{r["sel"]} “{r["text"][:24]}”' for r in nh[:6]] + ([f"{len(nh)} of {len(rows)} sampled elements"]),
                         "hover = default look", "one step lighter/darker on the scale",
                         "Hover is how a pointer user learns something is interactive. Usually it is the same color one step along the scale.", rects=[[r["rect"]["x"], r["rect"]["y"], r["rect"]["w"], r["rect"]["h"]] for r in nh[:6]], article="Design every state"))
        if rows_btn and len(na) == len(rows_btn) and len(rows_btn) >= 2:
            out.append(F("STATES", "LOW", "No visible pressed (:active) state on any sampled element",
                         [f"{len(rows_btn)} buttons/links pressed with the mouse held down"], "pressed = hover/default", "one more step darker, or a small scale-down",
                         "Pressed confirms the click landed. Usually one more step down the scale.", article="Design every state"))
    else: X.nv.append("STATES: hover/pressed not probed (--no-states or image input)")
    if st and st["focus"]:
        fr = [f for f in st["focus"] if "id" in f]
        invis = [f for f in fr if not f["visible"]]
        ua = [f for f in fr if f["visible"] and f["uaOnly"]]
        X.metrics["focus_probed"] = len(fr)
        if invis:
            out.append(F("STATES", "HIGH", "Keyboard focus is invisible",
                         [f'{f["sel"]} “{f["text"][:24]}”' for f in invis[:6]] + [f"{len(invis)} of {len(fr)} tabbed elements show no change"],
                         "focus = default look (outline removed?)", "visible focus-visible ring using the brand step",
                         "A keyboard user cannot tell where they are. Every focusable element needs a focus look.",
                         rects=[[f["rect"]["x"], f["rect"]["y"], f["rect"]["w"], f["rect"]["h"]] for f in invis[:6] if f["rect"]], article="Design every state"))
        elif ua and len(ua) == len(fr) and len(fr) >= 2:
            out.append(F("STATES", "LOW", "Focus uses only the browser's default ring",
                         [f"{len(fr)} tabbed elements, all browser default"], "UA default outline", "designed focus-visible state (ring in a brand step)",
                         "Works, but it is not designed. The default ring can clash with the palette or vanish on some surfaces.", article="Design every state"))
    elif st is not None: X.nv.append("STATES: keyboard focus not probed (no focusable elements reached by Tab)")
    # disabled
    dis = [e for e in X.dom["elements"] if e["disabled"] and e["tag"] in ("button", "input", "select", "textarea", "a")]
    if dis:
        bad = []
        for e in dis:
            same = [x for x in X.dom["elements"] if not x["disabled"] and x["tag"] == e["tag"] and x["cls"] == e["cls"] and x["interactive"]
                    and x["fg"] == e["fg"] and x["bgOwn"] == e["bgOwn"] and x["opacity"] == e["opacity"] and x["borderColor"] == e["borderColor"]]
            if same: bad.append(e)
        if bad:
            out.append(F("STATES", "MEDIUM", "Disabled looks the same as enabled",
                         [short(e) for e in bad[:5]], "disabled = enabled colors/opacity", "disabled step (grey step or reduced opacity, no hover)",
                         "People will keep clicking something that cannot respond.", rects=[rect_of(e) for e in bad[:5]], article="Design every state"))
    else: X.nv.append("STATES: no disabled control on this screen, disabled look not verified")
    return out

def page_bg_lch(dom, img):
    c = dom["canvasBg"]
    if dom.get("bodyBg") and dom["bodyBg"][3] > 0: c = dom["bodyBg"][:3]
    if c is not None: return c, lch(c)
    m = crop_mode(img, {"x": 0, "y": 0, "w": img.shape[1], "h": min(img.shape[0], 900)})
    return m, lch(m)

def accent_of(dom):
    c = brand_from_dom(dom)
    if not c: return None
    return list(max(c, key=c.get))

def check_dark(X):
    out = []
    if X.dom is None: X.nv.append("DARK: needs the DOM"); return out
    if X.ddom is None:
        X.nv.append("DARK: no dark variant detected (prefers-color-scheme and .dark / data-theme toggles changed nothing), so every dark-mode check is not verified")
        X.metrics["dark"] = "none"
        return out
    dom, img = X.ddom, X.dimg
    bg, (bL, bC, bH) = page_bg_lch(dom, img)
    X.metrics["dark"] = {"mode": X.dark_how, "page_bg": hex_of(bg), "L": round(bL, 3)}
    fails = []
    if bL < 0.10:
        fails.append(("pure", F("DARK", "MEDIUM", "Dark mode background is (near) pure black",
                    [f"page background {hex_of(bg)} (OKLab L {bL:.2f})"], hex_of(bg), "dark grey, OKLab L ≈ 0.15–0.25, tinted toward the brand hue",
                    "Pure black makes surfaces unable to get darker for depth and glares against white text. Dark greys let elevation read.", article="Don't just flip colors for dark mode")))
    if bL >= 0.10:
        big_black = [e for e in dom["elements"] if flat_color(e) and lch(flat_color(e))[0] < 0.05 and e["rect"]["w"] * e["rect"]["h"] >= 40000]
        if big_black:
            fails.append(("pure", F("DARK", "MEDIUM", "Large surfaces in dark mode are pure black",
                        [f'{short(e)} {hex_of(flat_color(e))}' for e in big_black[:4]], "#000000 surfaces", "dark grey, OKLab L ≈ 0.15–0.25",
                        "Pure black leaves no room to go darker for depth and glares against light text.", article="Don't just flip colors for dark mode")))
    # elevation
    surf = []
    for e in dom["elements"]:
        if e["interactive"] or e["hasText"] and e["rect"]["h"] < 40: continue
        b = flat_color(e)
        if not b or not e["parentBg"] or e["rect"]["w"] * e["rect"]["h"] < 6000: continue
        if not (e["radius"] >= 6 or e["boxShadow"] or e["borderW"] >= 1): continue   # card-like surfaces only
        if deltaE(b, e["parentBg"]) < 0.02: continue
        surf.append((e, lch(b)[0] - lch(e["parentBg"])[0]))
    if len(surf) >= 2:
        darker = [(e, d) for e, d in surf if d < -0.01]
        X.metrics["dark_surfaces"] = {"n": len(surf), "darker_than_parent": len(darker)}
        if len(darker) >= 2 and len(darker) / len(surf) >= 0.4:
            fails.append(("elev", F("DARK", "MEDIUM", "Raised surfaces are darker than what they sit on",
                        [f'{short(e)} ΔL {d:+.2f} vs its parent' for e, d in darker[:5]] + [f"{len(darker)} of {len(surf)} surfaces"],
                        "elevated surface darker than the page", "each elevation level slightly lighter than the one below",
                        "In dark UIs light replaces shadow: higher = lighter. Darker cards read as holes, not as objects on top.", article="Don't just flip colors for dark mode")))
    # accents
    la, da = accent_of(X.dom), accent_of(dom)
    if getattr(X, "dark_is_default", False): la = None
    if la and da:
        lL, lC, lH = lch(la); dL, dC, dH = lch(da)
        X.metrics["accent_light_dark"] = {"light": hex_of(la), "dark": hex_of(da), "C_light": round(lC, 3), "C_dark": round(dC, 3)}
        if hex_of(la) == hex_of(da) and lC > 0.12:
            fails.append(("acc", F("DARK", "LOW", "Brand/accent color is identical in light and dark",
                        [f"{hex_of(la)} in both (chroma {lC:.2f})"], f"{hex_of(la)} in both modes", f"a less saturated variant, e.g. chroma ≈ {lC*0.8:.2f}, a step lighter",
                        "Bright saturated colors vibrate on dark surfaces. Use a less saturated, slightly lighter version.", article="Don't just flip colors for dark mode")))
    neon = [e for e in dom["elements"] if e["hasText"] and e["fg"][3] > 0.5 and lch(e["fg"])[1] > 0.20 and lch(e["fg"])[0] > 0.72 and e["tag"] not in TEXT_TAGS_SKIP]
    if neon:
        out.append(F("DARK", "LOW", "Neon-bright saturated text on dark",
                     [f'{short(e)} {hex_of(e["fg"])} (C {lch(e["fg"])[1]:.2f})' for e in neon[:4]], "chroma > 0.20 at L > 0.72", "desaturated: chroma ≈ 0.10–0.15",
                     "The brightest colors need to be toned down in dark mode.", rects=[], article="Don't just flip colors for dark mode"))
    # mechanical inversion
    ll = page_bg_lch(X.dom, X.img)[1][0]
    if len(fails) >= 2 and la and da and hex_of(la) == hex_of(da):
        fails.append(("inv", F("DARK", "MEDIUM", "Dark mode looks like the light theme inverted",
                    [f"page L light {ll:.2f} → dark {bL:.2f}, accent unchanged, plus {len(fails)} issues above"], "inverted", "dark theme designed separately: dark greys, lighter elevation, softened accents",
                    "Dark mode isn't your light design with colors reversed.", article="Don't just flip colors for dark mode")))
    out += [f for _, f in fails]
    # contrast already handled in check_contrast
    return out

def check_color_only(X):
    out = []
    if not X.dom: X.nv.append("COLORONLY: needs the DOM"); return out
    els = X.dom["elements"]; byparent = collections.defaultdict(list)
    for e in els: byparent[e["parentId"]].append(e)
    # a) red/colored field borders without message or icon
    bad = []
    for e in els:
        if e["tag"] not in ("input", "textarea", "select") and not re.search(r"error|invalid", e["cls"], re.I): continue
        red = (e["borderW"] >= 1 and e["borderColor"][3] > 0.5 and chroma_ok(e["borderColor"], 0.10) and zone(lch(e["borderColor"])[2]) == "red") or \
              any(sh["color"][3] > 0.3 and chroma_ok(sh["color"], 0.10) and zone(lch(sh["color"])[2]) == "red" for sh in e["boxShadow"]) or e["ariaInvalid"]
        if not red or e["tag"] not in ("input", "textarea", "select"): continue
        msg = bool(e["describedBy"])
        sibs = [s for s in byparent.get(e["parentId"], []) if s["id"] != e["id"]]
        for s_ in sibs:
            if s_["hasText"] and s_["tag"] != "label" and (zone(lch(s_["fg"])[2]) == "red" and chroma_ok(s_["fg"], 0.08) or re.search(r"error|invalid|message|alert|hint|help", s_["ctx"])): msg = True
            if s_["tag"] == "svg" or s_["hasIconChild"]: msg = True
        par = [x for x in els if str(x["id"]) == str(e["parentId"])]
        if par and par[0]["hasIconChild"]: msg = True
        if not msg: bad.append(e)
    if bad:
        out.append(F("COLORONLY", "HIGH", "Error state shown by color alone",
                     [f'{short(e)}: red border/outline, no message, no icon, no aria-describedby' for e in bad[:5]],
                     "red border only", "red border + icon + one short message (aria-describedby)",
                     "Some people won't notice a red border and others can't tell it from the normal one.", rects=[rect_of(e) for e in bad[:5]], article="Don't rely on color alone"))
    # b) selected/active state differing only by color
    sel_bad = []
    for e in els:
        info = X.dom["selInfo"].get(str(e["id"]))
        if info and info["colorDiff"] and not info["nonColorDiff"]: sel_bad.append(e)
    if sel_bad:
        out.append(F("COLORONLY", "MEDIUM", "Selected/active state differs from its siblings by color only",
                     [f'{short(e)}: only {X.dom["selInfo"][str(e["id"])]["colorDiff"]} change' for e in sel_bad[:5]],
                     "selected = same weight, underline, border, icon; only color", "color + weight / underline / indicator bar / check icon",
                     "Without the color the selected item is indistinguishable (and many users can't tell the colors apart).", rects=[rect_of(e) for e in sel_bad[:5]], article="Don't rely on color alone"))
    # c) inline links distinguished by color only
    links = [e for e in els if e["inP"] and e["interactive"] and "underline" not in e["deco"] and e["fontWeight"] <= e.get("parentWeight", 400)]
    if links:
        low = [e for e in links if contrast(e["fg"][:3], e["parentFg"][:3]) < 3.0]
        out.append(F("COLORONLY", "MEDIUM" if low else "LOW", "Links inside text have no underline (told apart by color only)",
                     [f'{short(e)}: link vs text {contrast(e["fg"][:3], e["parentFg"][:3]):.1f}:1, no underline, same weight' for e in links[:5]],
                     "color is the only cue" + (" and it is < 3:1" if low else ""), "underline (or ≥3:1 plus another cue on hover/focus)",
                     "Links that differ from the sentence only by hue vanish for people who can't tell the hues apart.", rects=[rect_of(e) for e in links[:5]], article="Don't rely on color alone"))
    # d) red/green values with no sign/icon/word
    nums = []
    for e in els:
        if not e["hasText"] or e["fg"][3] < 0.5 or e["hasIconChild"]: continue
        c = e["fg"][:3]
        if lch(c)[1] < 0.09 or zone(lch(c)[2]) is None: continue
        if re.fullmatch(r"[\$€£]?\s?\d[\d.,]*\s?[%kKmM]?", e["text"].strip()): nums.append(e)
    zs = {zone(lch(e["fg"][:3])[2]) for e in nums}
    if len(nums) >= 2 and len(zs) >= 2:
        out.append(F("COLORONLY", "HIGH", "Numbers coded red/green with no sign, arrow or label",
                     [f'{short(e)} ({hex_of(e["fg"])})' for e in nums[:6]], "value + hue only", "+/− sign or ▲▼ icon (and the color as a bonus)",
                     "Red vs green is the classic invisible difference for color-blind users. The same applies to charts.", rects=[rect_of(e) for e in nums[:6]], article="Don't rely on color alone"))
    # e) charts
    ch = [e for e in els if e["tag"] == "svg" and e.get("svg") and e["rect"]["w"] >= 120 and e["rect"]["h"] >= 80 and e["svg"]["shapes"] >= 3 and len(e["svg"]["colors"]) >= 3
          and not e["svg"]["hasText"] and not e["svg"]["legendNear"] and not e["svg"]["hasTitle"]
          and (re.search(r"chart|graph|plot|recharts|visx|donut|pie|sparkline|(?:^|[\s_-])bars?(?:$|[\s_-])", e["ctx"] + " " + e["cls"], re.I) or e["svg"].get("barHeights", 0) >= 3)]
    if ch:
        out.append(F("COLORONLY", "MEDIUM", "Chart series told apart by color only (no labels, legend or title)",
                     [f'{short(e)}: {len(e["svg"]["colors"])} colors, {e["svg"]["shapes"]} shapes, no <text>/legend' for e in ch[:4]],
                     "colors only", "direct labels on the data (legend as backup), patterns or markers",
                     "Label your data instead of expecting people to match colors.", rects=[rect_of(e) for e in ch[:4]], article="Don't rely on color alone"))
    if X.dom.get("canvases"): X.nv.append(f"COLORONLY: {X.dom['canvases']} <canvas> element(s) (charts?) cannot be inspected")
    return out

def check_tints(X):
    out = []; clusters = X.stats["clusters"] if X.stats else []
    brand = X.brand_lch if getattr(X, "brand", None) else None
    if not brand and clusters:
        sat = [c for c in clusters if c["C"] >= 0.10 and c["share"] >= 0.004]
        if sat: b = max(sat, key=lambda c: c["share"]); brand = (b["L"], b["C"], b["H"])
    X.brand_for_tint = brand
    # greys
    neutrals = collections.Counter()
    if X.dom:
        for e in X.dom["elements"]:
            if e["hasText"] and e["fg"][3] > 0.5 and e["tag"] not in TEXT_TAGS_SKIP: neutrals[tuple(int(x) for x in e["fg"][:3])] += 1
            b = flat_color(e)
            if b: neutrals[tuple(int(x) for x in b)] += 1
            if e["borderW"] >= 1 and e["borderColor"][3] > 0.3: neutrals[tuple(int(x) for x in e["borderColor"][:3])] += 1
        neutrals = {c: n for c, n in neutrals.items() if lch(c)[1] < 0.025 and c != (255, 255, 255)}
    else:
        neutrals = {tuple(rgb_of(c["hex"])): c["share"] * 1000 for c in clusters if c["C"] < 0.025 and c["hex"] != "#ffffff"}
    X.metrics["neutral_count"] = len(neutrals)
    if brand and brand[1] >= 0.08 and len(neutrals) >= 3:
        tot = sum(neutrals.values()); pure = sum(n for c, n in neutrals.items() if lch(c)[1] < 0.004)
        meanC = sum(lch(c)[1] * n for c, n in neutrals.items()) / tot
        X.metrics["neutral_mean_chroma"] = round(meanC, 4); X.metrics["neutral_pure_share"] = round(pure / tot, 2)
        if pure / tot >= 0.7:
            top = sorted(neutrals.items(), key=lambda kv: -kv[1])[:6]
            rows = []
            for c, n in top:
                L = lch(c)[0]; rows.append((hex_of(c), hex_of(oklch_to_rgb_in_gamut(L, 0.012 if 0.1 < L < 0.99 else 0.004, brand[2]))))
            out.append(F("TINTGREY", "LOW", "Greys are pure grey next to a strong brand hue",
                         [f"{pure/tot*100:.0f}% of grey usage has chroma < 0.004; brand hue H{brand[2]:.0f}, chroma {brand[1]:.2f}"] + [f"{a} → {b}" for a, b in rows],
                         "chroma ≈ 0 neutrals", f"same lightness, chroma ≈ 0.01, hue H{brand[2]:.0f}",
                         "Pure grey looks slightly foreign beside a strong brand color. A tiny dose of brand hue makes it cohere (warm brand → warm grey).",
                         article="Tint your greys"))
    elif not brand: X.nv.append("TINTGREY: no brand-colored element to tint toward")
    # shadows
    if not X.dom: X.nv.append("TINTSHADOW: needs the DOM"); return out
    sh = []
    for e in X.dom["elements"]:
        for s_ in e["boxShadow"] + e["textShadow"] + e["filterShadow"]:
            c = s_["color"]
            if c[3] >= 0.04 and lch(c[:3])[1] < 0.015 and lch(c[:3])[0] < 0.8 and not (s_["blur"] == 0 and s_["y"] == 0): sh.append((e, s_)); break
    surf_chromatic = [x for x in sh if X.dom and lch(x[0]["bgEff"])[1] >= 0.03]
    seen_sh = {}
    for e, s_ in sh: seen_sh.setdefault((tuple(int(x) for x in s_["color"][:3]), round(s_["color"][3], 2), round(s_["blur"])), (e, s_, [])) [2].append(e)
    if sh and (brand and brand[1] >= 0.08 or surf_chromatic):
        ex = sh[0][1]["color"]; H = brand[2] if brand else lch(sh[0][0]["bgEff"])[2]
        sug = oklch_to_rgb_in_gamut(0.25, 0.05, H)
        out.append(F("TINTSHADOW", "LOW", "Shadows are pure black/grey",
                     [f'{short(e)} +{len(es)-1} more: rgba({int(s_["color"][0])},{int(s_["color"][1])},{int(s_["color"][2])},{s_["color"][3]:.2f}) blur {s_["blur"]:.0f}px' if len(es) > 1 else f'{short(e)}: rgba({int(s_["color"][0])},{int(s_["color"][1])},{int(s_["color"][2])},{s_["color"][3]:.2f}) blur {s_["blur"]:.0f}px' for e, s_, es in list(seen_sh.values())[:4]],
                     "black/grey at low opacity", f"rgba({int(sug[0])},{int(sug[1])},{int(sug[2])},{ex[3]:.2f}) — same opacity, color taken from the surface/brand (H{H:.0f})",
                     "Real shadows pick up the color around them. A little brand hue in the shadow looks more natural than plain black.", rects=[rect_of(e) for e, _ in sh[:6]], article="Tint your shadows"))
    elif not sh: X.metrics["shadows"] = "none found"
    return out

def check_scale_names(X):
    out = []
    if not X.dom: X.nv.append("SCALE/NAMES: needs the DOM (CSS custom properties, classes)"); return out
    dom = X.dom
    colorvars = [v for v in dom["vars"] if v.get("rgb") and not v["name"].startswith("--tw-") and v["rgb"][3] > 0]
    names = {}
    for v in colorvars: names.setdefault(v["name"], v)
    X.metrics["color_vars"] = len(names)
    cls = collections.Counter(classify_token(n) for n in names)
    X.metrics["token_classes"] = dict(cls)
    # ---- names
    app = [n for n in names if classify_token(n) == "appearance"]
    opq = [n for n in names if classify_token(n) == "opaque"]
    tw = collections.Counter(m.group(0) for c in dom["classes"] for m in [TW_UTIL.search(c)] if m)
    arb = [c for c in dom["classes"] if TW_ARB.search(c)]
    lits = dom["lits"]["count"]
    if not names:
        distinct = {hex_of(e["fg"]) for e in dom["elements"] if e["hasText"]} | {hex_of(flat_color(e)) for e in dom["elements"] if flat_color(e)}
        if lits >= 10 or len(distinct) >= 8:
            out.append(F("NAMES", "MEDIUM", "No color tokens: raw values everywhere",
                         [f"0 color custom properties; {lits} literal color declarations in stylesheets; {len(distinct)} distinct colors rendered"] + dom["lits"]["samples"][:3],
                         "raw hex/rgb in rules", "role tokens (--text-secondary, --surface, --accent, --error) pointing at scale steps",
                         "Name colors by their job so dark mode, rebrands and handoff are one change instead of a hunt.", article="Name colors by their job"))
    else:
        if app:
            out.append(F("NAMES", "MEDIUM" if len(app) >= 3 else "LOW", "Tokens named for how they look, not what they do",
                         app[:8], "e.g. " + ", ".join(app[:3]), "role names: " + ", ".join(f"--{('text-secondary','surface','accent-solid')[i]}" for i in range(3)),
                         "'blue-button' stops being true the day the button changes. Name the job: text-secondary, error, interactive.", article="Name colors by their job"))
        if opq:
            out.append(F("NAMES", "LOW", "Meaningless token names", opq[:8], ", ".join(opq[:3]), "role names", "Opaque names force every reader to look the value up.", article="Name colors by their job"))
        roles = [n for n in names if classify_token(n) == "role"]
        if not roles and cls.get("primitive"):
            out.append(F("NAMES", "LOW", "Only hue-named ramps, no role tokens",
                         [f"{cls['primitive']} primitive ramp steps; 0 role-named tokens"], "--blue-600 used directly", "--interactive → --blue-600",
                         "A role tier on top of the ramp is what makes dark mode and rebrands cheap.", article="Name colors by their job"))
    vu = dom["varUse"]
    if vu["primitive"] >= 5 and vu["primitive"] > vu["semantic"]:
        out.append(F("NAMES", "LOW", "Components reference ramp steps directly",
                     dom["varUse"]["samples"] + [f'{vu["primitive"]} declarations use a primitive vs {vu["semantic"]} using a role token'], "var(--blue-600) in component rules", "var(--interactive)",
                     "Components should point at roles, not shades.", article="Name colors by their job"))
    if names and lits >= 15:
        out.append(F("NAMES", "LOW", "Raw color values next to a token system",
                     [f"{lits} literal colors in stylesheet rules"] + dom["lits"]["samples"][:3], "literal hex/rgb", "var(--role-token)", "Raw values will not follow a theme or rebrand.", article="Name colors by their job"))
    if len(tw) >= 6 and not [n for n in names if classify_token(n) == "role"]:
        out.append(F("NAMES", "LOW", "Appearance-named utility classes carry the whole palette",
                     [f"{len(tw)} distinct, e.g. " + ", ".join(list(tw)[:6])], "text-gray-500 / bg-blue-600", "role aliases (@theme --color-text-muted, --color-accent) used by components",
                     "Utilities like bg-blue-600 are fine as primitives, but with no role layer a rebrand means touching every component.", article="Name colors by their job"))
    if len(arb) >= 5:
        out.append(F("NAMES", "LOW", f"{len(arb)} arbitrary one-off color classes", arb[:6], "bg-[#3b82f6]-style values", "a scale step or role token",
                     "One-off values are how a palette drifts.", article="Build a scale without inventing shades"))
    # ---- scale: ramp quality
    ramps = collections.defaultdict(dict)
    for n, v in names.items():
        m = re.fullmatch(r"--(?:color-)?([a-z]+)-(50|100|200|300|400|500|600|700|800|900|950)", n)
        if m: ramps[m.group(1)][int(m.group(2))] = v["rgb"][:3]
    X.metrics["ramps"] = {k: sorted(v) for k, v in ramps.items()}
    used_rgbs = [list(c) for c in {tuple(int(x) for x in e["fg"][:3]) for e in dom["elements"] if e["hasText"]} | {tuple(int(x) for x in flat_color(e)) for e in dom["elements"] if flat_color(e)}]
    for fam, st in ramps.items():
        if len(st) < 4: continue
        if not any(deltaE(c, t) < 0.012 for t in st.values() for c in used_rgbs): continue   # only judge ramps the page actually uses
        ks = sorted(st); Ls = [lch(st[k])[0] for k in ks]; Hs = [lch(st[k])[2] for k in ks if lch(st[k])[1] > 0.02]
        probs = []
        if any(Ls[i] <= Ls[i + 1] for i in range(len(Ls) - 1)): probs.append("lightness not strictly decreasing 50→900")
        gaps = [Ls[i] - Ls[i + 1] for i in range(len(Ls) - 1)]
        if len(ks) >= 8 and gaps and min(gaps) > 0 and max(gaps) / min(gaps) > 6: probs.append(f"uneven steps (largest gap {max(gaps):.2f} vs smallest {min(gaps):.2f})")
        if Hs and max(Hs) - min(Hs) > 10 and not (max(Hs) - min(Hs) > 300): probs.append(f"hue drifts {max(Hs)-min(Hs):.0f}° across the ramp")
        if probs:
            out.append(F("SCALE", "LOW", f"The {fam} scale is uneven", [f"--{fam}-{k}: {hex_of(st[k])} (L {lch(st[k])[0]:.2f})" for k in ks[:10]] + probs,
                         "; ".join(probs), "10 steps, evenly spaced in perceived lightness, one hue", "A scale you can pick from only works if steps are predictable.", article="Build a scale without inventing shades"))
    # ---- scale: off-scale one-offs
    used = collections.Counter(); where = collections.defaultdict(list)
    for e in dom["elements"]:
        cs = []
        if e["hasText"] and e["fg"][3] > 0.5 and e["tag"] not in TEXT_TAGS_SKIP: cs.append(e["fg"][:3])
        b = flat_color(e)
        if b: cs.append(b)
        if e["borderW"] >= 1 and e["borderColor"][3] > 0.5: cs.append(e["borderColor"][:3])
        for c in cs:
            if lch(c)[1] >= 0.04:
                h = hex_of(c); used[h] += 1
                if len(where[h]) < 3: where[h].append(short(e))
    token_rgbs = [v["rgb"][:3] for v in names.values()]
    fams = []
    for h, n in used.most_common():
        L, C, H = lch(rgb_of(h))
        for f in fams:
            if hue_diff(f["H"], H) < 18: f["colors"].append((h, n)); break
        else: fams.append({"H": H, "colors": [(h, n)]})
    rows = []
    for f in fams:
        if len(f["colors"]) < 3: continue
        base = max(f["colors"], key=lambda kv: kv[1])[0]  # most used = the 'brand' step
        sc = scalelib.article_scale(base)
        offs = []
        for h, n in f["colors"]:
            if names and any(deltaE(rgb_of(h), t) < 0.012 for t in token_rgbs): continue
            if h == base: continue
            fit = scalelib.underlay_fit(h, base); st_, sh_, dE = scalelib.nearest_step(h, sc)
            offs.append((h, n, fit, st_, sh_, dE))
        if names:
            on = len(f["colors"]) - len(offs)
        shades = len(f["colors"])
        # "invented shades" = many distinct colors in one hue family and either no tokens or several off-token
        if (not names and shades >= 5) or (names and len(offs) >= 3):
            rows.append((f, base, offs, shades))
    for f, base, offs, shades in rows:
        locs = [f"{shades} distinct colors around H{f['H']:.0f}: " + ", ".join(h for h, _ in f["colors"][:8])]
        for h, n, fit, st_, sh_, dE in offs[:5]:
            locs.append(f"{h} ({where[h][0] if where[h] else ''}) → " + (f"= {base} at {int(fit[1]*100)}% over {fit[0]} ≈ step {st_}" if fit else f"nearest step {st_} {sh_} (ΔE {dE:.2f})"))
        out.append(F("SCALE", "MEDIUM" if shades >= 7 else "LOW", f"{shades} hand-picked shades of one hue instead of a scale",
                     locs, f"{shades} one-off colors", "10 steps 50–900 built from " + base + ": " + ", ".join(f"{k}:{v}" for k, v in scalelib.article_scale(base).items()),
                     "Pick a step instead of inventing a lighter shade for a background or a darker one for hover. Article trick: stack the brand color over black (darker steps) or white (lighter steps) and drop opacity in 20% increments.",
                     article="Build a scale without inventing shades"))
    # near-duplicate greys
    greys = [hex_of(c) for c in {tuple(int(x) for x in e["fg"][:3]) for e in dom["elements"] if e["hasText"]} if lch(c)[1] < 0.03]
    greys += [hex_of(flat_color(e)) for e in dom["elements"] if flat_color(e) and lch(flat_color(e))[1] < 0.03]
    greys = sorted(set(greys), key=lambda h: lch(rgb_of(h))[0])
    near = [(a, b) for i, a in enumerate(greys) for b in greys[i + 1:i + 3] if 0 < deltaE(rgb_of(a), rgb_of(b)) < 0.02]
    if len(near) >= 3 or len(greys) >= 12:
        out.append(F("SCALE", "LOW", f"{len(greys)} distinct greys, {len(near)} near-duplicates",
                     [f"{a} ≈ {b}" for a, b in near[:6]] + [f"all: {', '.join(greys[:14])}"], f"{len(greys)} greys", "one neutral scale (≈10 steps)",
                     "Near-identical greys are invented shades; each one is a future inconsistency.", article="Build a scale without inventing shades"))
    if not ramps and names and not any(k for k in ramps):
        pass
    return out

def check_lightness(X):
    out = []
    if not X.dom: X.nv.append("LIGHTNESS: needs the DOM"); return out
    fills = {}
    for e in X.dom["elements"]:
        b = flat_color(e)
        if b and lch(b)[1] >= 0.08 and 300 <= e["rect"]["w"] * e["rect"]["h"] <= 60000: fills.setdefault(hex_of(b), e)
    items = [(h, lch(rgb_of(h)), hsl_l(rgb_of(h)), e) for h, e in fills.items()]
    bad = []
    for i, (h1, l1, s1, e1) in enumerate(items):
        for h2, l2, s2, e2 in items[i + 1:]:
            if hue_diff(l1[2], l2[2]) > 40 and abs(s1 - s2) <= 0.06 and abs(l1[0] - l2[0]) > 0.12: bad.append((h1, l1, s1, h2, l2, s2, e1, e2))
    bad.sort(key=lambda t: -abs(t[1][0] - t[4][0]))
    if bad:
        h1, l1, s1, h2, l2, s2, e1, e2 = bad[0]
        out.append(F("LIGHTNESS", "LOW", "Same HSL lightness, visibly different brightness",
                     [f"{h1} (HSL L {s1:.2f}, perceived L {l1[0]:.2f}) vs {h2} (HSL L {s2:.2f}, perceived L {l2[0]:.2f})" + (f" (+{len(bad)-1} more pairs)" if len(bad) > 1 else "")],
                     "equal numeric lightness", "match perceived lightness (OKLCH L) for colors that play the same role; confirm by eye",
                     "Yellow reads far brighter than blue at the same number. Don't trust the numbers, trust your eyes. The sheet shows both orderings side by side.",
                     rects=[rect_of(bad[0][6]), rect_of(bad[0][7])], article="Some colors are lighter than they look"))
    X.lightness_items = items
    return out

def check_in_place(X):
    out = []
    if not X.dom or X.img is None: X.nv.append("INPLACE: needs the DOM and a screenshot"); return out
    if not getattr(X, "brand", None): X.nv.append("INPLACE: no brand/clickable color found to judge"); return out
    brand = X.brand; rows = []; seen = {}
    for e in X.dom["elements"]:
        b = flat_color(e)
        if e["interactive"] and b and deltaE(b, brand) < 0.02 and e["rect"]["w"] * e["rect"]["h"] >= 600:
            sur = e["parentBg"] or e["bgEff"]
            ring = ring_color(X.img, e["rect"]); rend = crop_mode(X.img, e["rect"])
            if ring is None or rend is None: continue
            ratio = contrast(brand, ring); dE = deltaE(brand, rend)
            rows.append((e, ratio, dE, hex_of(ring), hex_of(rend)))
    X.in_place = rows
    X.metrics["inplace_surfaces"] = sorted({r[3] for r in rows})
    weak = [r for r in rows if r[1] < 3.0]
    shifted = [r for r in rows if r[2] > 0.03]
    if weak:
        out.append(F("INPLACE", "LOW", "Brand color loses separation on some surfaces it sits on",
                     [f'{short(e)}: {hex_of(brand)} on {s_} = {r:.2f}:1' for e, r, d, s_, _ in weak[:5]], f"{min(r[1] for r in weak):.2f}:1", "≥ 3:1 against every surface it touches",
                     "A color that looks right as a swatch can sink into a neighbor. Judged in place, not on the palette page.", rects=[rect_of(r[0]) for r in weak[:5]], article="Judge colors in place"))
    if shifted:
        out.append(F("INPLACE", "LOW", "Brand color renders differently than declared",
                     [f'{short(e)}: declared {hex_of(brand)} → rendered {rend} (ΔE {d:.2f})' for e, r, d, s_, rend in shifted[:4]], "overlay / opacity / filter altering it", "verify the intended value",
                     "Something (opacity, overlay, gradient, filter) changes the color on screen.", rects=[rect_of(r[0]) for r in shifted[:4]], article="Judge colors in place"))
    if not rows: X.nv.append("INPLACE: brand-colored interactive fills not found to sample")
    return out

# ----------------------------------------------------------------- report
POINTS = [  # (code, article point, what it checks)
    ("MUTE", "Mute most of your colors", "vivid-pixel share, vivid on clickable vs decoration"),
    ("GREY", "Do the greyscale test", "greyscale render, CTA luminance vs surround, same-grey hues, tonal range"),
    ("BRAND", "One brand color, lots of neutrals", "hue families in the rendered pixels"),
    ("PROP", "Use the 60-30-10 split", "k-means in OKLab, dominant / secondary / accent share"),
    ("SCALE", "Build a scale without inventing shades", "ramps 50–900, off-scale one-offs, near-duplicate greys, black/white underlay fit"),
    ("NAMES", "Name colors by their job", "token names, direct primitive use, raw literals, appearance classes"),
    ("STATUS", "Red for errors, green for success", "red/green on non-status elements, brand-vs-status hue collision"),
    ("CLICK", "One color for clickable things", "clickable hue reused on static text/icons/fills, number of clickable hues"),
    ("STATES", "Design every state", "hover, pressed, keyboard focus probed live; disabled vs enabled"),
    ("DARK", "Don't just flip colors for dark mode", "pure black, elevation direction, accent softened, inversion"),
    ("CONTRAST", "Check your contrast", "every text pair on its rendered background, light and dark"),
    ("COLORONLY", "Don't rely on color alone", "error borders, selected state, inline links, red/green numbers, charts"),
    ("LIGHTNESS", "Some colors are lighter than they look", "equal HSL L vs perceived L; sheet strip"),
    ("TINTGREY", "Tint your greys", "neutral chroma vs brand hue"),
    ("INPLACE", "Judge colors in place", "brand color measured on the surfaces it renders on, crops on the sheet"),
    ("TINTSHADOW", "Tint your shadows", "box/text/drop shadow colors"),
]

def build_report(X, findings):
    findings = sorted(findings, key=lambda f: (SEV[f["severity"]], [p[0] for p in POINTS].index(f["check"]) if f["check"] in [p[0] for p in POINTS] else 99))
    L = [f"# Color audit: {X.target}", ""]
    L.append(f"Run {time.strftime('%Y-%m-%d %H:%M')} WIB · {X.width}px wide · " + ("URL/DOM + pixels" if X.dom else "screenshot only (pixel checks)") + (f" · dark: {X.metrics.get('dark', {}).get('mode', 'not found') if isinstance(X.metrics.get('dark'), dict) else 'not found'}"))
    L.append("")
    sev = collections.Counter(f["severity"] for f in findings)
    L.append(f"**Verdict: {'Block' if sev['HIGH'] else 'Approve'}** · HIGH {sev['HIGH']} · MEDIUM {sev['MEDIUM']} · LOW {sev['LOW']}")
    L.append("")
    L.append("Report only, nothing was repainted. `After` is a suggestion that keeps hue and moves lightness (emil-color repair rule).")
    L.append("")
    byc = collections.defaultdict(list)
    for f in findings: byc[f["check"]].append(f)
    if not findings: L.append("No actionable color findings."); L.append("")
    order = [p for p in POINTS if p[0] in byc]
    for code, point, _ in order:
        L.append(f"## {point}"); L.append("")
        L.append("| Severity | Location | Before | After | Why |"); L.append("| --- | --- | --- | --- | --- |")
        for f in byc[code]:
            loc = "<br>".join(x.replace("|", "\\|") for x in f["locations"][:6])
            L.append(f'| {f["severity"]} | **{f["title"]}**<br>{loc} | {f["before"].replace("|","\\|")} | {f["after"].replace("|","\\|")} | {f["why"]} |')
        L.append("")
    L.append("## Checklist coverage (article cheatsheet)"); L.append("")
    L.append("| Article point | Check | Result |"); L.append("| --- | --- | --- |")
    nvtxt = "\n".join(X.nv)
    for code, point, how in POINTS:
        n = len(byc.get(code, [])); partial = any(s.startswith(code) or s.startswith(code + ":") or s.startswith("SCALE/NAMES") and code in ("SCALE", "NAMES") for s in X.nv)
        res = f"{n} finding(s)" if n else ("not verified" if partial and not X.dom else "pass")
        if partial and n == 0 and X.dom: res = "pass (partly not verified, see below)"
        L.append(f"| {point} | {how} | {res} |")
    L.append("")
    if X.metrics:
        L.append("## Measurements"); L.append("")
        L.append("```json"); L.append(json.dumps(X.metrics, indent=1, default=str)[:3500]); L.append("```"); L.append("")
    L.append("## Not verified"); L.append("")
    for s in (sorted(set(X.nv)) or ["Nothing: every check ran."]): L.append(f"- {s}")
    if X.dom and X.dom.get("blockedSheets"): L.append(f"- {X.dom['blockedSheets']} cross-origin stylesheet(s) could not be read, so tokens/state rules in them are missing.")
    L.append("- Eyes still decide: perceived lightness, whether hierarchy reads in the greyscale image, and the in-place crops on the sheet.")
    return "\n".join(L), findings

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target"); ap.add_argument("--out", default="color-audit-out"); ap.add_argument("--width", type=int, default=1440); ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--no-dark", action="store_true"); ap.add_argument("--no-states", action="store_true"); ap.add_argument("--src", help="also scan this source directory (scan_code.py)"); ap.add_argument("--brand", help="brand/clickable hex, overrides detection (e.g. #2563eb)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    global BRAND_OVERRIDE; BRAND_OVERRIDE = a.brand
    X = Ctx(); X.target, X.out, X.width = a.target, a.out, a.width
    X.nv, X.metrics, X.brand, X.states, X.grey = [], {}, None, None, None
    X.ddom = X.dimg = None; X.dark_how = None; X.dark_is_default = False; X.in_place = []; X.lightness_items = []; X.brand_for_tint = None
    is_img = a.target.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    if is_img:
        X.dom = None; X.img = load_img(a.target); Image.fromarray(X.img).save(os.path.join(a.out, "light.png"))
        X.nv.append("DOM checks (names, clickable color, states, color-only, shadows, tokens) need a URL or HTML file; only pixel checks ran")
    else:
        X.dom, png, X.states = capture(a.target, "light", a.width, a.height, a.out, "light", probe=not a.no_states)
        X.img = load_img(png)
    X.mask, X.photo_share = photo_mask(X.img.shape, X.dom)
    X.metrics["photo_excluded_share"] = round(X.photo_share, 3)
    X.stats = pixel_stats(X.img, X.mask)
    if not a.no_dark and not is_img:
        ddom, dpng, _ = capture(a.target, "dark", a.width, a.height, a.out, "dark")
        dimg = load_img(dpng); n = min(dimg.shape[0], X.img.shape[0])
        diff = np.abs(dimg[:n:6, ::6].astype(int) - X.img[:n:6, ::6].astype(int)).mean()
        X.dark_how = "prefers-color-scheme"
        if diff < 2.0:
            ddom, dpng, _ = capture(a.target, "light", a.width, a.height, a.out, "dark", force_dark_class=True)
            dimg = load_img(dpng); n = min(dimg.shape[0], X.img.shape[0])
            diff = np.abs(dimg[:n:6, ::6].astype(int) - X.img[:n:6, ::6].astype(int)).mean()
            X.dark_how = "class/data-theme toggle (simulated)"
        if diff >= 2.0: X.ddom, X.dimg = ddom, dimg
        else:
            X.ddom = X.dimg = None
            if page_bg_lch(X.dom, X.img)[1][0] < 0.35:   # the site is dark already: judge its default view as the dark theme
                X.ddom, X.dimg, X.dark_how, X.dark_is_default = X.dom, X.img, "page is dark by default (no light variant)", True
    findings = []
    for fn in (check_contrast, check_status, check_click, check_states, check_color_only, check_scale_names, check_tints, check_lightness, check_in_place, check_dark, check_mute, check_greyscale, check_proportion_brand):
        try: findings += fn(X)
        except Exception as ex:
            import traceback; traceback.print_exc(); X.nv.append(f"{fn.__name__}: crashed ({ex})")
    if a.src:
        import scan_code
        sf = scan_code.scan(a.src); findings += sf["findings"]; X.metrics["code_scan"] = sf["metrics"]
    md, findings = build_report(X, findings)
    open(os.path.join(a.out, "report.md"), "w").write(md)
    json.dump({"target": a.target, "metrics": X.metrics, "not_verified": sorted(set(X.nv)), "findings": findings}, open(os.path.join(a.out, "findings.json"), "w"), indent=1, default=str)
    try:
        import sheet; sheet.make_sheet(X, findings, os.path.join(a.out, "sheet.png"))
    except Exception:
        import traceback; traceback.print_exc()
    sev = collections.Counter(f["severity"] for f in findings)
    print(f"{a.target}: HIGH {sev['HIGH']} MEDIUM {sev['MEDIUM']} LOW {sev['LOW']} -> {a.out}/report.md")

if __name__ == "__main__":
    main()
