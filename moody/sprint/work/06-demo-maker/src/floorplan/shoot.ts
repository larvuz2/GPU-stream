/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V41's film: CADCraft's layer exports drawn on frame by frame, then looked at. `node shoot.ts <layer
 * folder> <frames folder> <seconds>`, with `NODE_PATH` on the global Playwright.
 *
 * Every line is one CADCraft exported (`make.py`); only the order they appear in, the colors (its
 * layer colors on its dark canvas), the camera, and the pen's crosshair are added here. The last frame
 * written beside the film, `still.png`, is the whole plan for the end card.
 * @module
 */
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [layers = '', folder = '', seconds = '15'] = process.argv.slice(2);
mkdirSync(folder, { recursive: true });

/** A layer: its color, stroke in screen pixels, and when it is drawn on. */
const LAYERS = [
  { name: 'A-WALL-PATT', color: '#eef2f8', width: 0, from: 1.1, to: 1.8 },
  { name: 'A-WALL', color: '#ffffff', width: 3.5, from: -1.6, to: 1.4 },
  { name: 'A-GLAZ', color: '#35d6e6', width: 2.2, from: 1.9, to: 2.7 },
  { name: 'A-DOOR', color: '#3ee07a', width: 2.6, from: 2.4, to: 3.2 },
  { name: 'A-EQPM', color: '#aab6c9', width: 2, from: 3.0, to: 3.9 },
  { name: 'A-FURN', color: '#93a0b5', width: 2, from: 3.4, to: 4.9 },
  { name: 'A-ANNO-TEXT', color: '#ffffff', width: 2.4, from: 4.6, to: 5.9 },
  { name: 'A-ANNO-DIMS', color: '#ffd84d', width: 2.2, from: 5.5, to: 7.0 },
  { name: 'A-ANNO-SYMB', color: '#d5dce8', width: 2, from: 6.4, to: 7.1 },
];

const groups = LAYERS.map((layer) => {
  const svg = readFileSync(join(layers, `${layer.name}.svg`), 'utf8');
  const shapes = svg.match(/<(polyline|path) [^>]*\/>/g) ?? [];
  return `<g id="${layer.name}">${shapes.join('')}</g>`;
}).join('');

const html = `<!doctype html><style>html,body{margin:0;background:#1f252e}svg{display:block}</style>
<svg width="1080" height="1920"><g id="cam">${groups}</g><g id="pen" stroke="#ffffff" stroke-width="1.5" fill="none">
<path d="M-34 0H34M0-34V34"/><rect x="-7" y="-7" width="14" height="14"/></g></svg>`;

/** Runs in the page: the frame at `t` seconds. */
const draw = `
const LAYERS = ${JSON.stringify(LAYERS)};
const ease = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
// Camera keys: time, the drawing's point at the middle, where that is on screen, pixels per millimeter.
const KEYS = [
  [0, 5200, 3900, 480, 770, 0.0665], [4.4, 5300, 3900, 480, 765, 0.068], [5.6, 5950, 3825, 490, 607, 0.069],
  [11.1, 5950, 3825, 490, 607, 0.069], [12.6, 4550, 6150, 480, 640, 0.2], [13.5, 4550, 6050, 480, 640, 0.21],
  [14.7, 5950, 3825, 490, 607, 0.069],
];
// The title and scale bar, far below the plan, would only show cut in half by the chat.
for (const shape of document.querySelectorAll('#cam polyline, #cam path')) {
  if (shape.getBBox().y > 9500 + 1450) shape.remove();
}
window.draw = (t) => {
  let i = 0;
  while (i < KEYS.length - 2 && t > KEYS[i + 1][0]) i++;
  const a = KEYS[i], b = KEYS[i + 1], k = ease((t - a[0]) / (b[0] - a[0]));
  const [cx, cy, x, y] = [1, 2, 3, 4].map((n) => a[n] + (b[n] - a[n]) * k);
  const s = a[5] * Math.pow(b[5] / a[5], k);
  document.getElementById('cam').setAttribute('transform',
    'translate(' + x + ' ' + y + ') scale(' + s + ') translate(' + -(cx + 500) + ' ' + -(9500 - cy) + ')');
  let tip = null;
  for (const layer of LAYERS) {
    const group = document.getElementById(layer.name);
    const done = (t - layer.from) / (layer.to - layer.from);
    // The furniture layer is switched off and on again as the chat asks.
    const off = layer.name === 'A-FURN' && t >= 9.0 && t < 13.7;
    group.style.display = off || done <= 0 ? 'none' : '';
    const shapes = group.children;
    for (let n = 0; n < shapes.length; n++) {
      const shape = shapes[n];
      if (layer.width === 0) {
        shape.setAttribute('fill', layer.color);
        shape.style.opacity = ease(done);
        continue;
      }
      // Each shape takes a slice of its layer's time, overlapping its neighbors.
      const part = Math.min(1, Math.max(0, (done * (shapes.length + 3) - n) / 4));
      const length = shape.getTotalLength();
      shape.setAttribute('stroke', layer.color);
      shape.setAttribute('stroke-width', layer.width / s);
      shape.style.visibility = part > 0 ? '' : 'hidden';
      shape.style.strokeDasharray = part < 1 ? length + ' ' + length : '';
      shape.style.strokeDashoffset = part < 1 ? length * (1 - part) : '';
      if (part > 0 && part < 1 && !tip) {
        tip = shape.getPointAtLength(length * part).matrixTransform(shape.getScreenCTM());
      }
    }
  }
  const pen = document.getElementById('pen');
  pen.style.display = tip ? '' : 'none';
  if (tip) pen.setAttribute('transform', 'translate(' + tip.x + ' ' + tip.y + ')');
};`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
await page.setContent(html);
await page.addScriptTag({ content: draw });
for (let n = 0; n < Math.round(Number(seconds) * 30); n++) {
  await page.evaluate(`draw(${String(n / 30)})`);
  await page.screenshot({ path: join(folder, `f${String(n).padStart(4, '0')}.png`) });
}
// The end card's plan sits higher and smaller, clear of the logo.
await page.evaluate('draw(14.9)');
await page.evaluate(`document.getElementById('cam').setAttribute('transform',
  'translate(490 560) scale(0.062) translate(-6450 -5675)')`);
await page.evaluate(`for (const s of document.querySelectorAll('#cam polyline')) s.setAttribute('stroke-width',
  String(Number(s.getAttribute('stroke-width')) * 0.069 / 0.062))`);
await page.screenshot({ path: join(folder, 'still.png') });
await browser.close();
