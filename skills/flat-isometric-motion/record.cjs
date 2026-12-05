// Deterministic 60fps capture: seek window.__seek(i/60), screenshot each frame.
//   node record.cjs <page.html-or-url> <outdir> <seconds> [width height]
// Env:
//   CHROME_PATH  path to a Chrome/Chromium binary (default: Playwright's "chrome" channel)
//   DSF          deviceScaleFactor, default 1 (4K from 1920x1080: DSF=2)
//   NOCAP=1      do not append ?cap (the page is then captured at its normal layout)
// Needs: npm i playwright-core, plus a local Chrome. Page must expose window.__seek(t).
// Encode (no audio):
//   ffmpeg -framerate 60 -i outdir/f%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p -an -r 60 out.mp4
const fs = require('fs');
const path = require('path');
let chromium;
try { ({ chromium } = require('playwright-core')); }
catch { console.error('playwright-core is missing: run `npm i playwright-core` next to record.cjs'); process.exit(1); }

(async () => {
  const [pageArg, dir, secs, w = '1080', h = '1080'] = process.argv.slice(2);
  if (!pageArg || !dir || !secs) {
    console.error('usage: node record.cjs <page.html-or-url> <outdir> <seconds> [width height]');
    process.exit(1);
  }
  let href = /^(file|https?):/i.test(pageArg) ? pageArg : 'file://' + path.resolve(pageArg);
  if (!process.env.NOCAP && !/[?&]cap\b/.test(href)) href += (href.includes('?') ? '&' : '?') + 'cap';
  fs.mkdirSync(dir, { recursive: true });
  const b = await chromium.launch({
    channel: process.env.CHROME_PATH ? undefined : 'chrome',
    executablePath: process.env.CHROME_PATH || undefined,
    args: ['--allow-file-access-from-files', '--force-color-profile=srgb'],
  });
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +(process.env.DSF || 1) });
  const errs = [];
  p.on('pageerror', (e) => errs.push(e.message));
  p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto(href);
  await p.waitForTimeout(200);
  if (!(await p.evaluate(() => typeof window.__seek === 'function'))) {
    console.error('window.__seek is not defined on the page (see SKILL.md, Capture and encode)');
    await b.close();
    process.exit(1);
  }
  const n = Math.round(+secs * 60);
  for (let i = 0; i < n; i++) {
    await p.evaluate((t) => window.__seek(t), i / 60);
    await p.screenshot({ path: `${dir}/f${String(i).padStart(4, '0')}.png` });
  }
  await b.close();
  if (errs.length) { console.error('PAGE ERRORS', errs); process.exit(1); }
})();
