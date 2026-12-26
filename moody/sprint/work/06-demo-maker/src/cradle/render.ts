/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

/**
 * Draws V95's frames from `stage.html` and the solved shapes:
 * `node --experimental-strip-types render.ts <work folder> [seconds,for,stills]`.
 * The folder holds `shapes.json` and `lines.png`, and receives `picture.mp4`, or `stills/` where seconds are named.
 *
 * @module
 */

import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';

interface Stage {
  draw(t: number): void;
  shapes: unknown;
  cad: HTMLImageElement;
}

declare const window: Stage;

const { chromium } = createRequire(import.meta.url)('playwright') as typeof import('playwright');
const END = 27.4;
const work = path.resolve(process.argv[2] ?? '.');
const stills = process.argv[3]?.split(',').map(Number);

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
await page.goto(`file://${path.join(import.meta.dirname, 'stage.html')}`);
const shapes: unknown = JSON.parse(await readFile(path.join(work, 'shapes.json'), 'utf8'));
const cad = `data:image/png;base64,${(await readFile(path.join(work, 'lines.png'))).toString('base64')}`;
await page.evaluate(async ([solved, source]) => {
  window.shapes = solved;
  window.cad = new Image();
  window.cad.src = source as string;
  await window.cad.decode();
  await document.fonts.ready;
}, [shapes, cad] as const);

const frame = async (t: number): Promise<Buffer> => {
  const url = await page.evaluate((at) => {
    window.draw(at);
    return document.querySelector('canvas')?.toDataURL('image/jpeg', 0.95) ?? '';
  }, t);
  return Buffer.from(url.slice(url.indexOf(',') + 1), 'base64');
};

if (stills) {
  await mkdir(path.join(work, 'stills'), { recursive: true });
  for (const [i, t] of stills.entries()) await writeFile(path.join(work, 'stills', `${String(i).padStart(3, '0')}.jpg`), await frame(t));
} else {
  const encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
    '-crf', '15', '-pix_fmt', 'yuv420p', path.join(work, 'picture.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = 0; n < Math.round(END * 30); n += 1) {
    if (!encoder.stdin.write(await frame(n / 30))) await once(encoder.stdin, 'drain');
  }
  encoder.stdin.end();
  const [code] = await once(encoder, 'close');
  if (code !== 0) throw new Error('ffmpeg could not encode the picture');
}
await browser.close();
