/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws V99 from `stage.html`: `node render.ts <folder> flat` writes the picture PhotoCraft cuts,
 * `node render.ts <folder> still <seconds...>` writes single frames, and `node render.ts <folder> video`
 * writes the silent `picture.mp4`. The folder holds `times.json` (the cue seconds), `mask.png` (PhotoCraft's
 * cut-out) and `layers.png` (its window). Needs `NODE_PATH` on the global Playwright.
 * @module
 */
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [folder = '', mode = 'video', ...rest] = process.argv.slice(2);
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
const files: Record<string, [string | Buffer, string]> = { 'stage.html': [readFileSync(new URL('stage.html', import.meta.url)), 'text/html'] };
await page.route('http://stage.local/**', (route: any) => {
  const name = new URL(route.request().url()).pathname.slice(1);
  if (name === 'font.ttf') return route.fulfill({ body: readFileSync(process.env.FONT ?? ''), contentType: 'font/ttf' });
  const [body, contentType] = files[name] ?? [readFileSync(join(folder, name)), 'image/png'];
  return route.fulfill({ body, contentType });
});
await page.goto('http://stage.local/stage.html');
await page.addStyleTag({ content: '@font-face{font-family:"Archivo Black";src:url(/font.ttf)}' });
await page.waitForFunction(() => (globalThis as any).ready);
await page.evaluate(async (all: boolean) => (globalThis as any).load(all ? 'mask.png' : null, all ? 'layers.png' : null), mode !== 'flat');
const png = async (expression: string): Promise<Buffer> => Buffer.from((await page.evaluate(expression) as string).split(',')[1] ?? '', 'base64');

if (mode === 'flat') {
  writeFileSync(join(folder, 'flat.png'), await png('window.flat()'));
  writeFileSync(join(folder, 'ridge.json'), await page.evaluate('JSON.stringify(window.ridge)') as string);
} else {
  const times = readFileSync(join(folder, 'times.json'), 'utf8');
  const T = JSON.parse(times) as { end: number };
  const shot = (t: number, type: string): Promise<Buffer> => png(`(window.frame(${t}, ${times}), document.getElementById('c').toDataURL('${type}', .97))`);
  if (mode === 'still') {
    for (const t of rest) writeFileSync(join(folder, `s${t}.png`), await shot(Number(t), 'image/png'));
  } else {
    const encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', join(folder, 'picture.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let n = 0; n < Math.round(T.end * 30); n++) {
      if (!encoder.stdin.write(await shot(n / 30, 'image/jpeg'))) await new Promise((r) => encoder.stdin.once('drain', r));
    }
    encoder.stdin.end();
    await new Promise((r) => encoder.on('close', r));
  }
}
await browser.close();
