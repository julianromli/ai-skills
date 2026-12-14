#!/usr/bin/env python3
"""Source-side color checks (tokens, literals, shadows, state classes, dark mode). Report-only.
  scan_code.py <dir> [--json]
Complements audit_screen.py; findings use the same format (Location = path:line)."""
import os, re, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colorlib import classify_token, TW_UTIL, TW_ARB

EXT = (".css", ".scss", ".less", ".html", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".astro", ".mdx")
SKIP = {"node_modules", ".git", ".next", "dist", "build", ".turbo", ".output", "coverage", ".venv", "out", ".nuxt", ".svelte-kit", ".vercel"}
COLOR_LIT = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\([^)]*\)|\bhsla?\([^)]*\)|\boklch\([^)]*\)")
VAR_DEF = re.compile(r"^\s*(--[\w-]+)\s*:\s*([^;]+);?")
STATUS_CTX = re.compile(r"suspend|active|inactive|banned|blocked|enabled|disabled|online|offline|live|error|danger|invalid|destruct|delete|fail|alert|success|valid|positive|warning|critical|negative|status|check|approved|paid|badge|toast", re.I)

def F(check, sev, title, locs, before, after, why, article):
    return {"check": check, "severity": sev, "title": title, "locations": locs, "before": before, "after": after, "why": why, "rects": [], "article": article}

def files(root):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            if f.endswith(EXT) and not f.endswith(".min.js") and os.path.getsize(os.path.join(dp, f)) < 600_000: yield os.path.join(dp, f)

def scan(root):
    defs, lits, blacksh, tw, arb, nofocus, red, green = [], [], [], collections.Counter(), [], [], [], []
    hover = focus = active = dark = 0; files_n = 0
    for p in files(root):
        files_n += 1; rel = os.path.relpath(p, root)
        try: lines = open(p, errors="ignore").read().splitlines()
        except Exception: continue
        txt = "\n".join(lines)
        hover += len(re.findall(r"hover:|:hover", txt)); focus += len(re.findall(r"focus-visible|focus:|:focus", txt)); active += len(re.findall(r"active:|:active", txt))
        dark += len(re.findall(r"\bdark:|\.dark\b|prefers-color-scheme:\s*dark|data-theme", txt))
        has_focus = bool(re.search(r"focus-visible|focus:ring|focus:outline|focus:border|:focus", txt))
        for i, ln in enumerate(lines, 1):
            for n_, v_ in re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", ln):
                if COLOR_LIT.search(v_) or re.search(r"oklch|#[0-9a-f]{3,8}", v_, re.I): defs.append((n_, rel, i))
            ln = re.sub(r"--[\w-]+\s*:\s*[^;}]+", "", ln)
            for c in COLOR_LIT.findall(ln):
                if not ln.strip().startswith(("//", "*", "/*")): lits.append((rel, i, c)); break
            if re.search(r"shadow", ln, re.I) and re.search(r"rgba?\(\s*0\s*,\s*0\s*,\s*0|#000\b|#000000|shadow-black|black/", ln): blacksh.append((rel, i, ln.strip()[:90]))
            for t in TW_UTIL.findall(ln): tw[t] += 1
            if TW_ARB.search(ln): arb.append((rel, i, TW_ARB.search(ln).group(0)))
            if re.search(r"outline-none|outline:\s*(none|0)\b|focus:outline-none", ln) and not has_focus: nofocus.append((rel, i, ln.strip()[:90]))
            if re.search(r"(?:text|bg|border)-(?:red|rose)-\d00", ln) and not STATUS_CTX.search(ln): red.append((rel, i, ln.strip()[:90]))
            if re.search(r"(?:text|bg|border)-(?:green|emerald)-\d00", ln) and not STATUS_CTX.search(ln): green.append((rel, i, ln.strip()[:90]))
    out = []; names = {}
    for n, f, i in defs: names.setdefault(n, (f, i))
    cls = collections.Counter(classify_token(n) for n in names if not n.startswith("--tw-"))
    app = [f"{f}:{i}  {n}" for n, (f, i) in names.items() if classify_token(n) == "appearance"]
    opq = [f"{f}:{i}  {n}" for n, (f, i) in names.items() if classify_token(n) == "opaque"]
    if app: out.append(F("NAMES", "MEDIUM" if len(app) >= 3 else "LOW", "Tokens named for how they look", app[:8], ", ".join(a.split()[-1] for a in app[:3]), "role names (--text-secondary, --surface, --accent)", "Appearance names break the day the value changes.", "Name colors by their job"))
    if opq: out.append(F("NAMES", "LOW", "Meaningless token names", opq[:8], ", ".join(a.split()[-1] for a in opq[:3]), "role names", "Opaque names force a lookup.", "Name colors by their job"))
    roles = [n for n in names if classify_token(n) == "role"]
    if names and not roles: out.append(F("NAMES", "LOW", "Color tokens exist but none are role-named", [f"{len(names)} tokens, all hue/primitive"], "--blue-600 in components", "--interactive → --blue-600", "A role tier makes dark mode and rebrands cheap.", "Name colors by their job"))
    if not names and len(lits) >= 10: out.append(F("NAMES", "MEDIUM", "No color tokens: literals everywhere", [f"{r}:{i}  {c}" for r, i, c in lits[:6]] + [f"{len(lits)} literal colors in {files_n} files"], "raw hex/rgb", "role tokens", "Name colors by their job so changes are one edit.", "Name colors by their job"))
    elif names and len(lits) >= 20:
        byf = collections.Counter(r for r, _, _ in lits)
        out.append(F("NAMES", "LOW", "Raw color literals next to a token system", [f"{r}:{i}  {c}" for r, i, c in lits[:6]] + [f"{len(lits)} total; top files: " + ", ".join(f"{f}({n})" for f, n in byf.most_common(3))], "literal values", "var(--role-token)", "Raw values will not follow a theme.", "Name colors by their job"))
    if len(tw) >= 6 and not roles: out.append(F("NAMES", "LOW", "Palette carried by appearance-named utilities only", [f"{len(tw)} distinct: " + ", ".join(list(tw)[:6])], "bg-blue-600 everywhere", "role aliases in @theme", "A rebrand touches every component.", "Name colors by their job"))
    if len(arb) >= 5: out.append(F("SCALE", "LOW", f"{len(arb)} arbitrary one-off color classes", [f"{r}:{i}  {c}" for r, i, c in arb[:6]], "bg-[#…]", "a scale step / token", "One-offs are how a palette drifts.", "Build a scale without inventing shades"))
    if blacksh: out.append(F("TINTSHADOW", "LOW", "Black shadows", [f"{r}:{i}  {t}" for r, i, t in blacksh[:6]] + ([f"+{len(blacksh)-6} more"] if len(blacksh) > 6 else []), "rgba(0,0,0,.x)", "same alpha, tinted with the surface/brand hue", "Real shadows pick up surrounding color.", "Tint your shadows"))
    if nofocus: out.append(F("STATES", "MEDIUM", "outline removed with no focus style anywhere in the same file (verify: a wrapper may draw the ring)", [f"{r}:{i}  {t}" for r, i, t in nofocus[:6]], "outline: none", "focus-visible ring", "Keyboard users lose their place.", "Design every state"))
    if hover >= 5 and focus == 0: out.append(F("STATES", "MEDIUM", "Hover is styled, focus never is", [f"{hover} hover rules/classes, 0 focus-visible/focus rules"], "hover only", "hover + focus-visible + active", "Every interactive element needs all its states.", "Design every state"))
    elif hover >= 5 and active == 0: out.append(F("STATES", "LOW", "No pressed (:active) styling anywhere", [f"{hover} hover vs 0 active"], "no pressed", "one step darker on press", "Pressed confirms the click landed.", "Design every state"))
    if red: out.append(F("STATUS", "LOW", "red-* utilities on lines with no error/destructive context", [f"{r}:{i}  {t}" for r, i, t in red[:5]], f"{len(red)} lines", "brand/neutral, red only for errors", "Red should mean problem.", "Keep red for errors, green for success"))
    if green: out.append(F("STATUS", "LOW", "green-* utilities on lines with no success context", [f"{r}:{i}  {t}" for r, i, t in green[:5]], f"{len(green)} lines", "brand/neutral, green only for success", "Green should mean ok.", "Keep red for errors, green for success"))
    metrics = {"files": files_n, "color_tokens": len(names), "token_classes": dict(cls), "literal_colors": len(lits), "tailwind_appearance_utils": len(tw), "hover/focus/active": [hover, focus, active], "dark_mode_refs": dark}
    return {"findings": out, "metrics": metrics}

if __name__ == "__main__":
    r = scan(sys.argv[1]); print(json.dumps(r if "--json" in sys.argv else r["metrics"], indent=1))
    for f in r["findings"]: print(f'[{f["severity"]}] {f["check"]} {f["title"]}'); [print("   ", l) for l in f["locations"][:4]]
