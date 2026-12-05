# Third-party notices

## Echo motion blur: @web-kits/motion-blur (MIT)

`iso-engine.js` (`ISO.echo`, `ISO.travel`, `ISO.MB`) is a port of the "Echo" technique from
`@web-kits/motion-blur` by Raphael Salaja (https://www.raphaelsalaja.com/work/motion-blur).
The port re-projects each copy from the 3D pose instead of moving HTML layers; the shutter model,
0.5px rest threshold, copy count, 255ths opacity split and `plus-lighter` blending come from the package.

```
MIT License

Copyright (c) 2026 Raphael Salaja

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## GSAP (not bundled)

Pages built with this skill use GSAP 3 for timelines. It is not shipped in this folder.
Install it per project and copy the file next to the page so the page opens from `file://`
and captures offline:

```
npm i gsap@3 playwright-core
cp node_modules/gsap/dist/gsap.min.js ./gsap.min.js
```

GSAP is free for commercial use under the Standard "No Charge" licence (https://gsap.com/standard-license/).
It forbids use in no-code visual animation builders that compete with Webflow, and forbids removing
the licence banner at the top of `gsap.min.js`. Keep that banner if you commit the file.
