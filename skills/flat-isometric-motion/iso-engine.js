// Tiny isometric engine: 3D points -> 2D path strings. Shapes that rotate in 3D are
// re-projected every frame, so their outlines never get scaled and strokes stay uniform.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const v = {
    add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
    sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
    mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
    dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
    cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
    norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
    // Rodrigues rotation of vector p around unit axis k by angle a (radians)
    rot: (p, k, a) => {
      const c = Math.cos(a), s = Math.sin(a), d = v.dot(k, p), x = v.cross(k, p);
      return [p[0] * c + x[0] * s + k[0] * d * (1 - c), p[1] * c + x[1] * s + k[1] * d * (1 - c), p[2] * c + x[2] * s + k[2] * d * (1 - c)];
    },
  };

  // quaternions (w, x, y, z) for orientation blends
  const q = {
    axis: (k, a) => { const s = Math.sin(a / 2); return [Math.cos(a / 2), k[0] * s, k[1] * s, k[2] * s]; },
    mul: (a, b) => [
      a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
      a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
      a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
      a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0],
    ],
    apply: (r, p) => {
      const [w, x, y, z] = r;
      const t = [2 * (y * p[2] - z * p[1]), 2 * (z * p[0] - x * p[2]), 2 * (x * p[1] - y * p[0])];
      return [p[0] + w * t[0] + (y * t[2] - z * t[1]), p[1] + w * t[1] + (z * t[0] - x * t[2]), p[2] + w * t[2] + (x * t[1] - y * t[0])];
    },
    slerp: (a, b, t) => {
      let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
      if (d < 0) { b = b.map((n) => -n); d = -d; }
      if (d > 0.9995) { const r = a.map((n, i) => n + (b[i] - n) * t); const l = Math.hypot(...r); return r.map((n) => n / l); }
      const th = Math.acos(d), s = Math.sin(th);
      const wa = Math.sin((1 - t) * th) / s, wb = Math.sin(t * th) / s;
      return a.map((n, i) => n * wa + b[i] * wb);
    },
  };

  function projector(origin, ex, ey) {
    const P = (p) => [origin[0] + p[0] * ex[0] + p[1] * ey[0], origin[1] + p[0] * ex[1] + p[1] * ey[1] - p[2]];
    // direction that points at the viewer (null space of the projection, +z side)
    let V = v.cross([ex[0], ey[0], 0], [ex[1], ey[1], -1]);
    if (V[2] < 0) V = v.mul(V, -1);
    P.V = v.norm(V);
    P.ex = ex; P.ey = ey; P.o = origin;
    return P;
  }

  const r2 = (n) => Math.round(n * 100) / 100;
  const pathOf = (pts, close = true) => 'M' + pts.map((p) => r2(p[0]) + ' ' + r2(p[1])).join('L') + (close ? 'Z' : '');
  const pathMany = (list) => list.map((pts) => pathOf(pts)).join('');

  // points on a circle in 3D: centre c, in-plane unit axes a and b
  function ring(c, a, b, r, seg = 36) {
    const out = [];
    for (let i = 0; i < seg; i++) {
      const t = (i / seg) * Math.PI * 2;
      out.push(v.add(c, v.add(v.mul(a, r * Math.cos(t)), v.mul(b, r * Math.sin(t)))));
    }
    return out;
  }

  function hull(pts) {
    const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [], up = [];
    for (const x of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], x) <= 0) lo.pop(); lo.push(x); }
    for (let i = p.length - 1; i >= 0; i--) { const x = p[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], x) <= 0) up.pop(); up.push(x); }
    up.pop(); lo.pop();
    return lo.concat(up);
  }

  function el(tag, attrs, parent) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }

  // Catmull-Rom through keyed 2D points [{t, p:[x,y]}]
  function track(keys) {
    return (t) => {
      if (t <= keys[0].t) return keys[0].p;
      if (t >= keys[keys.length - 1].t) return keys[keys.length - 1].p;
      let i = 0;
      while (keys[i + 1].t < t) i++;
      const k0 = keys[Math.max(0, i - 1)], k1 = keys[i], k2 = keys[i + 1], k3 = keys[Math.min(keys.length - 1, i + 2)];
      const u = (t - k1.t) / (k2.t - k1.t), u2 = u * u, u3 = u2 * u;
      return [0, 1].map((j) => 0.5 * (2 * k1.p[j] + (-k0.p[j] + k2.p[j]) * u + (2 * k0.p[j] - 5 * k1.p[j] + 4 * k2.p[j] - k3.p[j]) * u2 + (-k0.p[j] + 3 * k1.p[j] - 3 * k2.p[j] + k3.p[j]) * u3));
    };
  }

  // Live: measured delta clamped to [1/240, 1/24]. Capture (__seek): set fixed=true for exactly 1/60.
  function shutterClock() {
    const c = { dt: 1 / 60, fixed: false, last: 0 };
    c.tick = () => {
      if (c.fixed) { c.dt = 1 / 60; return; }
      const now = performance.now();
      c.dt = c.last ? Math.min(1 / 24, Math.max(1 / 240, (now - c.last) / 1000)) : 1 / 60;
      c.last = now;
    };
    return c;
  }

  // Panel scale. Sets --k (stroke scale, always panel px / 380) on the panel and svg.__k
  // (screen px per viewBox unit, for blur streaks). Adds body.cap when the URL has ?cap
  // (full-bleed capture). Call once; it re-measures on resize and returns the measure fn.
  // Never call the returned fn inside render().
  function fit(svg, onChange) {
    const panel = svg.parentNode;
    if (/[?&]cap\b/.test(location.search)) document.body.classList.add('cap');
    const measure = () => {
      const w = panel.getBoundingClientRect().width || 380;
      panel.style.setProperty('--k', String(w / 380));
      svg.__k = w / svg.viewBox.baseVal.width;
      if (onChange) onChange(w);
    };
    measure();
    addEventListener('resize', measure);
    return measure;
  }

  // Back-to-front order for axis-aligned footprints {x0,x1,y0,y1} (larger x and smaller y are closer).
  // A is behind B when they are separated on x with overlapping y (A left), or on y with overlapping x
  // (A higher y). Diagonal pairs have no constraint. Ties keep input order, so pass grid items row by row.
  // Returns the items in paint order. Centre-depth sorting is NOT used: a wide part's centre sits
  // nearer than a short neighbour that it must cover.
  function paintOrder(items) {
    const E = 1e-6, n = items.length, behind = Array.from({ length: n }, () => []), indeg = new Array(n).fill(0);
    const ovl = (a0, a1, b0, b1) => Math.min(a1, b1) - Math.max(a0, b0) > E;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const A = items[i], B = items[j];
      let first = -1;
      if (ovl(A.y0, A.y1, B.y0, B.y1)) first = A.x1 <= B.x0 + E ? i : B.x1 <= A.x0 + E ? j : -1;
      if (first < 0 && ovl(A.x0, A.x1, B.x0, B.x1)) first = A.y0 >= B.y1 - E ? i : B.y0 >= A.y1 - E ? j : -1;
      if (first < 0) continue;
      const second = first === i ? j : i;
      behind[first].push(second); indeg[second]++;
    }
    const out = [], done = new Array(n).fill(false);
    for (let k = 0; k < n; k++) {
      let pick = -1;
      for (let i = 0; i < n; i++) if (!done[i] && indeg[i] === 0) { pick = i; break; }
      if (pick < 0) for (let i = 0; i < n; i++) if (!done[i]) { pick = i; break; } // cycle: break by input order
      done[pick] = true; out.push(items[pick]);
      behind[pick].forEach((j) => indeg[j]--);
    }
    return out;
  }

  // Footprint pairs that overlap by more than eps world units in x and y. Must be [] for a grid of caps.
  function overlaps(items, eps = 0.01) {
    const bad = [];
    for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
      const A = items[i], B = items[j];
      if (Math.min(A.x1, B.x1) - Math.max(A.x0, B.x0) > eps && Math.min(A.y1, B.y1) - Math.max(A.y0, B.y0) > eps) bad.push([A, B]);
    }
    return bad;
  }

  window.ISO = { v, q, projector, pathOf, pathMany, ring, hull, el, track, r2, shutterClock, fit, paintOrder, overlaps };
})();

// ---------------------------------------------------------------------------------------------
// Motion blur: a port of the "Echo" technique from @web-kits/motion-blur (Raphael Salaja, MIT,
// Copyright (c) 2026 Raphael Salaja). Licence text: THIRD_PARTY.md.
// Original: https://www.raphaelsalaja.com/work/motion-blur and the npm package @web-kits/motion-blur.
// Same maths as the package:
//   * a virtual shutter open for `shutter/360` of the display frame time (default 180°)
//   * streak = furthest any tracked point travels while the shutter is open (px on screen)
//   * streak <= 0.5px -> clear: one sharp copy, no blending (crisp at rest)
//   * otherwise count = min(16, max(2, ceil(streak / 1.5))) copies, sampled along the path at
//     u = i/(count-1) - 0.5 of the open window, each at a whole-255ths share of opacity that sums
//     to 255, added with mix-blend-mode: plus-lighter inside an isolated group (a camera's box blur)
// The package moves HTML layers with DOMMatrix samples; here each copy is re-projected from the
// scene's own 3D pose at its sub-frame time, so the streak follows arcs, flips and spins exactly.
(function () {
  // 90° keeps mid-flight items readable; 180° (package default) smears them. Per-element opts override.
  const MB = { shutter: 90, spacing: 1.5, copies: 16, enabled: true };

  // echo(parent, makeCopy, opts)
  //   makeCopy(g, i) builds one copy's SVG nodes inside the <g> it is given and returns a handle
  //   object (any shape, e.g. {top, front, sil}). The engine sets handle.g = g when the handle has
  //   no g. paint(drawAt, streak) later calls drawAt(handle, u) with that same handle, u in [-0.5, 0.5].
  //   makeCopy runs lazily: once for copy 0, then once per extra copy the first time streak needs it.
  function echo(parent, makeCopy, opts = {}) {
    const opt = (k) => (opts[k] != null ? opts[k] : MB[k]);
    const host = ISO.el('g', {}, parent);
    host.style.isolation = 'isolate';
    const layers = [];
    const layer = (i) => {
      if (layers[i]) return layers[i];
      const g = ISO.el('g', {}, host), L = makeCopy(g, i) || {};
      if (!L.g) L.g = g;
      return (layers[i] = L);
    };
    layer(0);
    let blurred = false;
    function clear() {
      if (!blurred) return;
      blurred = false;
      layers.forEach((L, i) => {
        if (i === 0) { L.g.style.removeProperty('opacity'); L.g.style.removeProperty('mix-blend-mode'); }
        else L.g.style.display = 'none';
      });
    }
    return {
      host,
      open: () => (MB.enabled ? Math.max(0, opt('shutter')) / 360 : 0),
      // drawAt(layerNodes, u) draws one copy at shutter position u in [-0.5, 0.5]
      paint(drawAt, streak) {
        if (!MB.enabled || !(streak > 0.5)) { clear(); drawAt(layer(0), 0); return 0; }
        blurred = true;
        const count = Math.min(opt('copies'), Math.max(2, Math.ceil(streak / opt('spacing'))));
        for (let i = 0; i < Math.max(count, layers.length); i++) {
          if (i >= count) { layers[i].g.style.display = 'none'; continue; }
          const L = layer(i);
          // opacity is composited in 8 bits: whole 255ths that add up to 255 keep solids solid
          const share = Math.round(((i + 1) * 255) / count) - Math.round((i * 255) / count);
          L.g.style.display = '';
          L.g.style.opacity = String(share / 255);
          L.g.style.mixBlendMode = 'plus-lighter';
          drawAt(L, i / (count - 1) - 0.5);
        }
        return count;
      },
    };
  }

  // furthest travel between two sets of projected points, in screen px
  function travel(a, b, pxPerUnit) {
    let m = 0;
    for (let i = 0; i < a.length; i++) m = Math.max(m, Math.hypot(b[i][0] - a[i][0], b[i][1] - a[i][1]));
    return m * pxPerUnit;
  }

  ISO.MB = MB;
  ISO.echo = echo;
  ISO.travel = travel;
  ISO.open = () => (MB.enabled ? Math.max(0, MB.shutter) / 360 : 0);
})();
