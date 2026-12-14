#!/usr/bin/env python3
"""color-audit capture step: drives the agent-browser CLI and writes everything the scorer needs into an out dir.

  capture.py <https://url | page.html> --out DIR [--width 1440] [--height 900] [--no-dark] [--no-states]
             [--session NAME] [--agent-browser PATH] [--keep-open]

Standard library only. It runs exactly the agent-browser commands that SKILL.md lists under "Capture by hand",
so an agent can also run them one by one. Writes in DIR:
  capture.json            meta: url, size, dark method, agent-browser version
  light-dom.json          dom_probe.js result (light)         light.png      full-page screenshot
  dark-dom.json           same under prefers-color-scheme: dark   dark.png
  dark-class-dom.json     only when the media emulation changed nothing: class / data-theme toggle fallback   dark-class.png
  states.json             raw computed-style signatures for hover / pressed / keyboard focus
  state-hover.png state-press.png state-focus.png   element screenshots of the first sampled control
Then run: audit_screen.py --capture DIR --out DIR
"""
import argparse, json, os, re, shutil, subprocess, sys, time, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_H = 7000
SIG = ['color', 'backgroundColor', 'borderTopColor', 'borderTopWidth', 'outlineStyle', 'outlineColor', 'outlineWidth', 'boxShadow',
       'textDecorationLine', 'opacity', 'transform', 'filter', 'fontWeight', 'borderBottomWidth', 'borderBottomColor', 'backgroundImage']

class CaptureError(Exception):
    pass

# Headless Chrome reports (hover: none) and (pointer: coarse), so every hover: variant wrapped in
# @media (hover: hover) (Tailwind v4 does this) never applies and hover probing finds nothing.
# These launch args make the emulated browser report a mouse. They are launch settings, so pass them on every command.
LAUNCH_ARGS = "--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4"

class AB:
    def __init__(self, session, binary):
        self.session, self.bin = session, binary
    def run(self, *args, inp=None, timeout=120, check=True):
        p = subprocess.run([self.bin, "--session", self.session, "--args", LAUNCH_ARGS + "\n", "--json", *args], input=inp, capture_output=True, text=True, timeout=timeout)
        try: r = json.loads(p.stdout)
        except Exception: r = {"success": False, "error": (p.stdout or p.stderr)[:300]}
        if check and not r.get("success"):
            raise CaptureError(f"agent-browser {' '.join(args[:3])}: {str(r.get('error'))[:300]}")
        return r
    def ev(self, js, timeout=120):
        r = self.run("eval", "--stdin", inp=js, timeout=timeout)
        return (r.get("data") or {}).get("result")

def sleep(ms): time.sleep(ms / 1000)

LAZY_JS = """(async()=>{const H=document.documentElement.scrollHeight;
 for(let y=0;y<Math.min(H,%d);y+=Math.floor(innerHeight/2)){scrollTo(0,y);await new Promise(r=>setTimeout(r,90));}
 scrollTo(0,0);await new Promise(r=>setTimeout(r,500));return H})()""" % MAX_H

CLASS_TOGGLE_JS = """(()=>{const r=document.documentElement;r.classList.add('dark');r.classList.remove('light');
 r.setAttribute('data-theme','dark');r.setAttribute('data-mode','dark');r.style.colorScheme='dark';return true})()"""

def pick_sample(dom, n=10):
    """Buttons first, one control per visual signature."""
    els = [e for e in dom["elements"] if e["interactive"] and not e["disabled"] and e["inputType"] not in ("hidden",)]
    order = sorted(els, key=lambda e: (0 if e["tag"] == "button" or e["role"] == "button" else 1 if e["tag"] == "a" else 2))
    seen, sample = set(), []
    for e in order:
        key = (e["tag"], e["role"], tuple(e["fg"]), tuple(e["bgOwn"]), tuple(e["borderColor"]))
        if key in seen: continue
        if not (e["hasText"] or e["hasIconChild"] or e["tag"] in ("input", "select", "textarea")): continue
        seen.add(key); sample.append(e)
        if len(sample) >= n: break
    return els, sample

def load_page(ab, url, width, height, scheme):
    ab.run("open", url)
    ab.run("set", "viewport", str(width), str(height))
    ab.run("set", "media", scheme)
    ab.run("wait", "--load", "load", check=False)
    ab.run("wait", "--load", "networkidle", "--timeout", "6000", check=False)   # SPAs keep the network busy; best effort

def shoot(ab, path):
    ab.run("screenshot", "--full", path)

def probe_dom(ab, js_probe):
    ab.ev(LAZY_JS)
    return ab.ev("(" + js_probe + ")()", timeout=120)

def probe_states(ab, dom, outdir):
    els, sample = pick_sample(dom)
    ids = [e["id"] for e in els[:60]]
    base = ab.ev("(()=>{const o={};for(const id of %s){const el=document.querySelector('[data-ca-id=\"'+id+'\"]');if(el)o[id]=window.__caSigTree(el)}return o})()" % json.dumps(ids)) or {}
    probes = []
    for k, e in enumerate(sample):
        p = {"id": e["id"], "probed": False}
        try:
            prep_js = """(()=>{const el=document.querySelector('[data-ca-id="%d"]');if(!el)return null;
              el.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});const r=el.getBoundingClientRect();
              const cx=r.left+r.width/2,cy=r.top+r.height/2,t=document.elementFromPoint(cx,cy);
              return {cx,cy,w:r.width,h:r.height,top:!!(t&&(el===t||el.contains(t)||t.contains(el)))}})()""" % e["id"]
            prep = ab.ev(prep_js)
            if not prep or not prep["top"] or prep["w"] < 1: probes.append(p); continue
            getsig = "(()=>{const el=document.querySelector('[data-ca-id=\"%d\"]');return el?window.__caSigTree(el):null})()" % e["id"]
            ab.run("mouse", "move", "2", "2"); sleep(200)   # smooth-scroll sites need a beat before the rect is stable
            prep = ab.ev(prep_js) or prep
            p["base"] = ab.ev(getsig)
            ab.run("mouse", "move", str(prep["cx"]), str(prep["cy"])); sleep(380)
            p["hover"] = ab.ev(getsig)
            if k == 0: ab.run("screenshot", '[data-ca-id="%d"]' % e["id"], os.path.join(outdir, "state-hover.png"), check=False)
            ab.run("mouse", "down", "left"); sleep(260)
            p["active"] = ab.ev(getsig)
            if k == 0: ab.run("screenshot", '[data-ca-id="%d"]' % e["id"], os.path.join(outdir, "state-press.png"), check=False)
            ab.run("mouse", "move", "2", "2"); ab.run("mouse", "up", "left"); sleep(150)
            p["probed"] = True
        except CaptureError as ex:
            p["err"] = str(ex)[:120]
        probes.append(p)
    # keyboard focus: Tab through the first 14 focusables
    focus = []
    try:
        ab.ev("(()=>{scrollTo(0,0);document.activeElement&&document.activeElement.blur();return 1})()")
        ab.run("mouse", "move", "2", "2")
        for i in range(14):
            ab.run("press", "Tab"); sleep(260)
            f = ab.ev("""(()=>{const a=document.activeElement;const id=a&&a.getAttribute?a.getAttribute('data-ca-id'):null;
              return id===null?null:{id:+id,sig:window.__caSigTree(a)}})()""")
            if f:
                focus.append(f)
                if len(focus) == 1: ab.run("screenshot", os.path.join(outdir, "state-focus.png"), check=False)
    except CaptureError as ex:
        focus.append({"err": str(ex)[:120]})
    return {"sig_keys": SIG, "base": base, "probes": probes, "focus": focus}

def dom_change(a, b):
    """Share of elements whose text or background color differs between two probes of the same page."""
    n = min(len(a["elements"]), len(b["elements"]))
    if not n: return 0.0
    ch = sum(1 for x, y in zip(a["elements"], b["elements"]) if x["fg"] != y["fg"] or x["bgOwn"] != y["bgOwn"])
    return ch / n

def dump(path, obj):
    with open(path, "w") as f: json.dump(obj, f)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target"); ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=1440); ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--no-dark", action="store_true"); ap.add_argument("--no-states", action="store_true")
    ap.add_argument("--session", default="color-audit-" + uuid.uuid4().hex[:6]); ap.add_argument("--agent-browser", default=os.environ.get("AGENT_BROWSER_BIN", "agent-browser"))
    ap.add_argument("--keep-open", action="store_true")
    a = ap.parse_args()
    if not shutil.which(a.agent_browser):
        sys.exit("agent-browser not found. Install: npm i -g agent-browser && agent-browser install   (Linux: agent-browser install --with-deps)")
    os.makedirs(a.out, exist_ok=True)
    js_probe = open(os.path.join(HERE, "dom_probe.js")).read()
    url = a.target if re.match(r"^https?://", a.target) else "file://" + os.path.abspath(a.target)
    ab = AB(a.session, a.agent_browser)
    meta = {"url": url, "width": a.width, "height": a.height, "dark": None, "agent_browser": subprocess.run([a.agent_browser, "--version"], capture_output=True, text=True).stdout.strip()}
    try:
        load_page(ab, url, a.width, a.height, "light")
        dom = probe_dom(ab, js_probe); dump(os.path.join(a.out, "light-dom.json"), dom)
        shoot(ab, os.path.join(a.out, "light.png"))
        print(f"light: {len(dom['elements'])} elements, page height {dom['scroll']['h']}px")
        if not a.no_states:
            st = probe_states(ab, dom, a.out); dump(os.path.join(a.out, "states.json"), st)
            print(f"states: {sum(1 for p in st['probes'] if p['probed'])} controls hover/press probed, {len(st['focus'])} Tab stops")
        if not a.no_dark:
            ab.run("set", "media", "dark"); sleep(500)
            ddom = probe_dom(ab, js_probe); dump(os.path.join(a.out, "dark-dom.json"), ddom)
            shoot(ab, os.path.join(a.out, "dark.png"))
            ch = dom_change(dom, ddom); meta["dark"] = {"method": "prefers-color-scheme (agent-browser set media dark)", "changed_share": round(ch, 3)}
            print(f"dark: prefers-color-scheme emulated, {ch:.1%} of elements changed color")
            if ch < 0.10:   # site may key dark mode off a class / data-theme instead of the media query
                ab.run("set", "media", "light"); ab.ev(CLASS_TOGGLE_JS); sleep(500)
                cdom = probe_dom(ab, js_probe); dump(os.path.join(a.out, "dark-class-dom.json"), cdom)
                shoot(ab, os.path.join(a.out, "dark-class.png"))
                meta["dark"]["class_fallback_changed_share"] = round(dom_change(dom, cdom), 3)
                print(f"dark fallback: class/data-theme toggle, {dom_change(dom, cdom):.1%} changed")
        dump(os.path.join(a.out, "capture.json"), meta)
    finally:
        if not a.keep_open: ab.run("close", check=False)

if __name__ == "__main__":
    try: main()
    except CaptureError as e: sys.exit(f"capture failed: {e}")
