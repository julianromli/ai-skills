// Runs in the page. Returns a JSON-able snapshot of everything color-audit needs from the DOM.
() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const ccache = new Map();
  function norm(c) { // any CSS color -> [r,g,b,a] in sRGB (Chrome parses oklch/lab/color())
    if (!c || c === 'transparent') return [0, 0, 0, 0];
    if (ccache.has(c)) return ccache.get(c);
    cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data;
    // premultiplied rounding: recover straight color with the alpha from the string if possible
    let a = d[3] / 255, r = d[0], g = d[1], b = d[2];
    if (a > 0 && a < 1) { r = Math.min(255, Math.round(r / a)); g = Math.min(255, Math.round(g / a)); b = Math.min(255, Math.round(b / a)); }
    const out = [r, g, b, Math.round(a * 1000) / 1000]; ccache.set(c, out); return out;
  }
  const COLOR_RE = /(rgba?\([^)]*\)|oklch\([^)]*\)|oklab\([^)]*\)|lab\([^)]*\)|lch\([^)]*\)|hsla?\([^)]*\)|color\([^)]*\)|#[0-9a-fA-F]{3,8}\b)/g;
  function shadows(v) {
    if (!v || v === 'none') return [];
    const parts = []; let depth = 0, cur = '';
    for (const ch of v) { if (ch === '(') depth++; if (ch === ')') depth--; if (ch === ',' && depth === 0) { parts.push(cur); cur = ''; } else cur += ch; }
    parts.push(cur);
    return parts.map(p => {
      const m = p.match(COLOR_RE); const col = m ? norm(m[0]) : [0, 0, 0, 1];
      const nums = (p.replace(COLOR_RE, '').match(/-?\d*\.?\d+px/g) || []).map(parseFloat);
      return { color: col, inset: /inset/.test(p), x: nums[0] || 0, y: nums[1] || 0, blur: nums[2] || 0, spread: nums[3] || 0 };
    }).filter(s => s.color[3] > 0);
  }
  function over(top, bottom) { // [r,g,b,a] over [r,g,b,a]
    const a = top[3] + bottom[3] * (1 - top[3]); if (a === 0) return [0, 0, 0, 0];
    const f = i => (top[i] * top[3] + bottom[i] * bottom[3] * (1 - top[3])) / a;
    return [f(0), f(1), f(2), a];
  }
  const root = document.documentElement;
  const canvasBg = (() => { // page canvas: html bg, else body bg, else UA canvas
    for (const el of [root, document.body]) { const c = norm(getComputedStyle(el).backgroundColor); if (c[3] > 0) return c; }
    const cs = getComputedStyle(root).colorScheme || ''; return /dark/.test(cs) && !/light/.test(cs) ? [18, 18, 18, 1] : [255, 255, 255, 1];
  })();
  function effBg(el) { // composite ancestors' backgrounds; flag images/gradients as unknown
    const chain = []; let unknown = false, e = el;
    while (e && e.nodeType === 1) {
      const s = getComputedStyle(e);
      const bi = s.backgroundImage;
      const c = norm(s.backgroundColor);
      if (bi && bi !== 'none') { unknown = true; }
      chain.push(c);
      if (c[3] >= 1 && !(bi && bi !== 'none')) break;
      if (bi && bi !== 'none') break;
      e = e.parentElement;
    }
    let acc = canvasBg.slice();
    for (let i = chain.length - 1; i >= 0; i--) acc = over(chain[i], acc);
    return { rgb: acc.slice(0, 3).map(Math.round), unknown };
  }
  const INTERACTIVE = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=tab],[role=menuitem],[role=switch],[role=checkbox],[tabindex]:not([tabindex="-1"])';
  const sx = scrollX, sy = scrollY;
  function sel(el) {
    if (el.id) return el.tagName.toLowerCase() + '#' + el.id;
    const cls = (typeof el.className === 'string' ? el.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.');
    return el.tagName.toLowerCase() + (cls ? '.' + cls : '');
  }
  function ctx(el) { let s = '', e = el, n = 0; while (e && n < 4) { s += ' ' + (e.id || '') + ' ' + (typeof e.className === 'string' ? e.className : '') + ' ' + (e.getAttribute && (e.getAttribute('role') || '') + ' ' + (e.getAttribute('aria-live') || '') + ' ' + (e.getAttribute('data-state') || '')); e = e.parentElement; n++; } return s.toLowerCase().slice(0, 400); }
  const SIG = ['color', 'backgroundColor', 'borderTopColor', 'borderTopWidth', 'outlineStyle', 'outlineColor', 'outlineWidth', 'boxShadow', 'textDecorationLine', 'opacity', 'transform', 'filter', 'fontWeight', 'borderBottomWidth', 'borderBottomColor', 'backgroundImage'];
  window.__caSig = (el) => { const s = getComputedStyle(el); const o = {}; for (const k of SIG) o[k] = s[k]; return o; };

  window.__caSigTree = (el) => [el, ...Array.from(el.querySelectorAll('*')).slice(0, 8)].map(x => window.__caSig(x));
  const els = []; let nid = 0;
  const all = document.body.querySelectorAll('*');
  for (const el of all) {
    const tag = el.tagName.toLowerCase();
    if (['script', 'style', 'link', 'meta', 'noscript', 'head', 'template', 'path', 'g', 'defs', 'clippath', 'lineargradient', 'stop', 'use', 'symbol', 'title'].includes(tag)) continue;
    const s = getComputedStyle(el);
    if (s.display === 'none' || s.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (parseFloat(s.opacity) === 0) continue;
    let own = ''; for (const n of el.childNodes) if (n.nodeType === 3) own += n.textContent;
    own = own.replace(/\s+/g, ' ').trim();
    const interactive = el.matches(INTERACTIVE);
    let insideInteractive = !!el.closest('a[href],button,[role=button],[role=link],[role=tab],[role=menuitem],summary');
    const id = nid++; el.setAttribute('data-ca-id', id);
    const bg = effBg(el); const fgc = norm(s.color);
    const rec = {
      id, tag, sel: sel(el), cls: (typeof el.className === 'string' ? el.className : '').slice(0, 200), role: el.getAttribute('role') || '',
      rect: { x: r.left + sx, y: r.top + sy, w: r.width, h: r.height },
      text: own.slice(0, 60), hasText: own.length > 0, interactive, insideInteractive,
      pointer: s.cursor === 'pointer', disabled: el.disabled === true || el.getAttribute('aria-disabled') === 'true',
      fg: fgc, bgOwn: norm(s.backgroundColor), bgEff: bg.rgb, bgUnknown: bg.unknown,
      bgImage: s.backgroundImage !== 'none' ? s.backgroundImage.slice(0, 80) : '',
      borderColor: norm(s.borderTopColor), borderW: parseFloat(s.borderTopWidth) || 0, borderStyle: s.borderTopStyle,
      outline: { style: s.outlineStyle, w: parseFloat(s.outlineWidth) || 0, color: norm(s.outlineColor) },
      boxShadow: shadows(s.boxShadow), textShadow: shadows(s.textShadow),
      filterShadow: /drop-shadow/.test(s.filter) ? shadows(s.filter.replace(/.*drop-shadow\(([^)]*\)?[^)]*)\).*/, '$1')) : [],
      opacity: parseFloat(s.opacity), parentBg: el.parentElement ? effBg(el.parentElement).rgb : null,
      fontSize: parseFloat(s.fontSize), fontWeight: parseInt(s.fontWeight) || 400, deco: s.textDecorationLine,
      radius: parseFloat(s.borderTopLeftRadius) || 0, display: s.display, position: s.position,
      fill: tag === 'svg' ? norm(s.fill) : null, stroke: tag === 'svg' ? norm(s.stroke) : null,
      ariaInvalid: el.getAttribute('aria-invalid') === 'true' || (el.matches && el.matches(':user-invalid')),
      ariaSel: el.getAttribute('aria-selected') === 'true' || el.getAttribute('aria-current') && el.getAttribute('aria-current') !== 'false' || el.getAttribute('aria-pressed') === 'true' || el.getAttribute('aria-checked') === 'true' || /(^|\s)(active|selected|current|is-active|is-selected)(\s|$)/.test(typeof el.className === 'string' ? el.className : ''),
      describedBy: (el.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean).map(i => { const t = document.getElementById(i); return t ? t.textContent.trim().slice(0, 40) : ''; }).filter(Boolean),
      hasIconChild: !!el.querySelector('svg,img,i[class],[class*=icon]'),
      ctx: ctx(el), inputType: el.type || '', placeholder: tag === 'input' || tag === 'textarea' ? (el.placeholder || '') : '',
      parentId: el.parentElement && el.parentElement.getAttribute('data-ca-id'),
      inP: tag === 'a' && getComputedStyle(el).display === 'inline' && !!el.closest('p,li,span,div') && (() => { const p = el.parentElement; return !!p && p.textContent.trim().length > el.textContent.trim().length + 15 && !el.closest('nav,header,footer,[role=navigation],[role=menu],[role=tablist]'); })(),
    };
    if (rec.inP) { const p = el.parentElement; rec.parentFg = norm(getComputedStyle(p).color); rec.parentWeight = parseInt(getComputedStyle(p).fontWeight) || 400; }
    if (tag === 'svg') { // chart heuristic
      const shapes = el.querySelectorAll('path,rect,circle,ellipse,polygon,line');
      const cols = new Set(); shapes.forEach(sh => { const ss = getComputedStyle(sh); const f = norm(ss.fill), st = norm(ss.stroke); if (f[3] > 0 && ss.fill !== 'none') cols.add(f.slice(0, 3).join()); if (st[3] > 0 && ss.stroke !== 'none') cols.add(st.slice(0, 3).join()); });
      const hs = new Set(); el.querySelectorAll('rect').forEach(r => hs.add(Math.round(parseFloat(r.getAttribute('height')) || r.getBoundingClientRect().height)));
      rec.svg = { barHeights: hs.size, shapes: shapes.length, colors: [...cols].slice(0, 12), hasText: !!el.querySelector('text'), hasTitle: !!el.querySelector('title') || !!el.getAttribute('aria-label') || !!el.getAttribute('aria-labelledby'), legendNear: !!(el.closest('figure,section,div') && el.parentElement.parentElement && /legend|key/i.test(el.parentElement.parentElement.innerHTML.slice(0, 4000))) };
    }
    els.push(rec);
  }
  // sibling "style signature" for selected-state comparison
  const selInfo = {};
  for (const e of els) if (e.ariaSel) {
    const el = document.querySelector(`[data-ca-id="${e.id}"]`);
    const sibs = [...(el.parentElement ? el.parentElement.children : [])].filter(x => x !== el && x.tagName === el.tagName && !(x.getAttribute('aria-selected') === 'true' || x.getAttribute('aria-current') || x.getAttribute('aria-pressed') === 'true' || /(^|\s)(active|selected|current|is-active)(\s|$)/.test(x.className || '')));
    if (!sibs.length) continue;
    const a = window.__caSig(el), b = window.__caSig(sibs[0]);
    const nonColor = ['fontWeight', 'textDecorationLine', 'borderTopWidth', 'borderBottomWidth', 'outlineWidth', 'outlineStyle', 'transform', 'filter'];
    const strip = v => (v || '').replace(COLOR_RE, '');
    const nonColorDiff = nonColor.filter(k => a[k] !== b[k]).concat(strip(a.boxShadow) !== strip(b.boxShadow) ? ['boxShadow'] : [])
      .concat((el.querySelectorAll('svg,img').length !== sibs[0].querySelectorAll('svg,img').length) ? ['icon'] : [])
      .concat((el.textContent.trim() !== sibs[0].textContent.trim() && false) ? ['text'] : []);
    const colorDiff = ['color', 'backgroundColor', 'borderTopColor', 'borderBottomColor'].filter(k => a[k] !== b[k]);
    selInfo[e.id] = { nonColorDiff, colorDiff, sibText: sibs[0].textContent.trim().slice(0, 20) };
  }
  // stylesheets: custom properties, literal colors, state rules
  const vars = [], lits = { count: 0, samples: [] }, varUse = { primitive: 0, semantic: 0, other: 0, samples: [] };
  let blocked = 0, rulesSeen = 0; const stateRules = []; const darkSel = /\.dark|data-theme\s*=\s*["']?dark|data-mode\s*=\s*["']?dark|\[data-theme|color-scheme/i;
  const stateRe = /:(hover|focus-visible|focus|active|disabled)|\[disabled\]|\[aria-disabled=["']?true["']?\]/;
  const colorProps = ['color', 'background-color', 'background', 'border-color', 'border', 'outline', 'outline-color', 'box-shadow', 'fill', 'stroke', 'border-top-color', 'border-bottom-color', 'text-decoration-color'];
  function walk(rules, mq) {
    for (const rule of rules) {
      rulesSeen++;
      if (rule.cssRules && !rule.style) { walk(rule.cssRules, (rule.conditionText || rule.media && rule.media.mediaText || '') + ' ' + mq); continue; }
      if (!rule.style) continue;
      if (rule.cssRules && rule.cssRules.length) walk(rule.cssRules, mq); // nested
      const selText = rule.selectorText || '';
      for (let i = 0; i < rule.style.length; i++) {
        const p = rule.style[i], v = rule.style.getPropertyValue(p);
        if (p.startsWith('--')) { vars.push({ name: p, value: v.trim().slice(0, 120), sel: selText.slice(0, 80), mq: mq.trim().slice(0, 60) }); continue; }
        if (colorProps.includes(p)) {
          if (/var\(\s*--/.test(v)) {
            const m = v.match(/var\(\s*(--[\w-]+)/); const n = m ? m[1] : '';
            const k = /^--(?:color-)?[a-z]+-(?:50|100|200|300|400|500|600|700|800|900|950)$/.test(n) ? 'primitive' : 'semantic';
            varUse[k]++; if (k === 'primitive' && varUse.samples.length < 6) varUse.samples.push(selText.slice(0, 50) + ' { ' + p + ': ' + v.slice(0, 40) + ' }');
          } else if (COLOR_RE.test(v)) { COLOR_RE.lastIndex = 0; lits.count++; if (lits.samples.length < 8) lits.samples.push(selText.slice(0, 50) + ' { ' + p + ': ' + v.slice(0, 50) + ' }'); }
          COLOR_RE.lastIndex = 0;
        }
      }
      if (stateRe.test(selText) && stateRules.length < 6000) {
        const strip = selText.split(',').map(x => x.replace(/:(hover|focus-visible|focus-within|focus|active|disabled|enabled)\b/g, '').replace(/\[disabled\]|\[aria-disabled=["']?true["']?\]/g, '').trim()).filter(Boolean);
        const kinds = []; for (const k of ['hover', 'focus-visible', 'focus', 'active', 'disabled']) if (new RegExp(':' + k + '\\b').test(selText) || (k === 'disabled' && /\[disabled\]|aria-disabled/.test(selText))) kinds.push(k);
        stateRules.push({ strip: strip.join(','), kinds });
      }
    }
  }
  for (const ss of document.styleSheets) { try { walk(ss.cssRules, ''); } catch (e) { blocked++; } }
  // state-rule coverage per interactive element (static)
  const cover = {};
  const inter = els.filter(e => e.interactive).slice(0, 220);
  for (const e of inter) {
    const el = document.querySelector(`[data-ca-id="${e.id}"]`); const k = new Set();
    for (const r of stateRules) { try { if (el.matches(r.strip)) r.kinds.forEach(x => k.add(x)); } catch (_) { } }
    cover[e.id] = [...k];
  }
  // resolve vars to rgb
  const cs = getComputedStyle(root); const probe = document.createElement('span'); document.body.appendChild(probe);
  const resolved = {};
  for (const v of vars) {
    if (resolved[v.name + '|' + v.sel] !== undefined) continue;
    const val = cs.getPropertyValue(v.name).trim() || v.value;
    probe.style.color = ''; probe.style.color = val;
    if (probe.style.color) { const rgb = norm(getComputedStyle(probe).color); resolved[v.name + '|' + v.sel] = rgb; v.rgb = rgb; } else { resolved[v.name + '|' + v.sel] = null; }
  }
  probe.remove();
  const classes = new Set(); for (const e of els) (e.cls || '').split(/\s+/).forEach(c => c && classes.add(c));
  return {
    url: location.href, title: document.title, scroll: { w: root.scrollWidth, h: root.scrollHeight }, canvasBg: canvasBg.slice(0, 3), bodyBg: norm(getComputedStyle(document.body).backgroundColor),
    colorScheme: getComputedStyle(root).colorScheme, htmlClass: root.className, htmlTheme: root.getAttribute('data-theme') || '',
    elements: els, selInfo, cover, vars, lits, varUse, blockedSheets: blocked, rulesSeen, stateRuleCount: stateRules.length,
    classes: [...classes].slice(0, 6000), canvases: document.querySelectorAll('canvas').length,
    hasDisabled: document.querySelectorAll(':disabled,[aria-disabled=true]').length,
  };
}
