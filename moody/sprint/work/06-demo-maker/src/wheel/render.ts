/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws V115 from `stage.html`: `node render.ts <folder> still <seconds...>` writes single frames, `video` the silent
 * `picture.mp4`. Both read `times.json` (`film.py`) and `sprites/` (`wheel.py`). Needs `NODE_PATH` on the global
 * Playwright.
 * @module
 */
import { spawn } from 'node:child_process';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [folder = '', mode = 'video', ...rest] = process.argv.slice(2);
const clock = JSON.parse(readFileSync(join(folder, 'times.json'), 'utf8')) as { T: { end: number }; angle: number[]; step: number[] };
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', (error: Error) => console.error(error.message));
await page.route('http://stage.local/**', (route: any) => {
  const name = new URL(route.request().url()).pathname.slice(1);
  if (name === 'stage.html') {
    const font = readFileSync('/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf').toString('base64');
    const style = `<style>@font-face{font-family:"Archivo Black";src:url(data:font/ttf;base64,${font})}</style>`;
    return route.fulfill({ body: style + readFileSync(new URL(name, import.meta.url), 'utf8'), contentType: 'text/html; charset=utf-8' });
  }
  return route.fulfill({ body: readFileSync(join(folder, name)), contentType: 'image/png' });
});
await page.goto('http://stage.local/stage.html');
await page.waitForFunction('window.ready');
const sprites = readdirSync(join(folder, 'sprites')).map((name) => name.replace('.png', ''));
await page.evaluate(async (d: unknown) => { await document.fonts.load('40px "Archivo Black"'); await (globalThis as any).load(d); }, { clock, sprites });
const shot = async (n: number): Promise<Buffer> =>
  Buffer.from((await page.evaluate(`window.shot(${n})`) as string).split(',')[1] ?? '', 'base64');

if (mode === 'still') {
  for (const t of rest) writeFileSync(join(folder, `f${t.padStart(5, '0')}.jpg`), await shot(Math.round(Number(t) * 30)));
} else {
  const encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', join(folder, 'picture.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = 0; n < clock.angle.length; n++) {
    if (!encoder.stdin.write(await shot(n))) await new Promise((r) => encoder.stdin.once('drain', r));
  }
  encoder.stdin.end();
  await new Promise((r) => encoder.on('close', r));
}
await browser.close();
