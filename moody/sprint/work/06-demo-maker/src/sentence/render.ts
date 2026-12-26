/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Renders V72: `node render.ts <words.json> <mix.wav> <out.mp4> [seconds to still ...]`, with `NODE_PATH` on
 * the global Playwright. With times given, writes those frames as PNGs beside `out` and no film.
 * @module
 */
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const [wordsFile = '', sound = '', out = '', ...stills] = process.argv.slice(2);
const read = (path: string): unknown => JSON.parse(readFileSync(path, 'utf8'));
const words = read(wordsFile);
if (typeof words !== 'object' || words === null || !('seconds' in words) || typeof words.seconds !== 'number') {
  throw new Error('words.json names no length');
}

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
await page.goto(new URL('stage.html', import.meta.url).href);
await page.evaluate(([plan, spoken]: unknown[]) => {
  (globalThis as unknown as { setup: (a: unknown, b: unknown) => void }).setup(plan, spoken);
}, [read(fileURLToPath(new URL('plan.json', import.meta.url))), words]);

const frame = async (t: number): Promise<Buffer> => {
  await page.evaluate(`draw(${String(t)})`);
  return page.screenshot();
};

if (stills.length) {
  for (const t of stills) writeFileSync(`${out}.${t}.png`, await frame(Number(t)));
} else {
  const ffmpeg = spawn('ffmpeg', [
    '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-i', sound,
    '-af', 'volume=10.3dB,alimiter=limit=0.78:attack=3:release=60:level=false', '-ar', '48000', '-c:v', 'libx264', '-preset', 'slow', '-crf', '19',
    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out,
  ], { stdio: ['pipe', 'inherit', 'inherit'] });
  const closed = once(ffmpeg, 'close');
  for (let n = 0; n < Math.round(words.seconds * 30); n++) {
    if (!ffmpeg.stdin.write(await frame(n / 30))) await once(ffmpeg.stdin, 'drain');
  }
  ffmpeg.stdin.end();
  const [code] = await closed;
  if (code !== 0) throw new Error(`ffmpeg ended with ${String(code)}`);
}
await browser.close();
