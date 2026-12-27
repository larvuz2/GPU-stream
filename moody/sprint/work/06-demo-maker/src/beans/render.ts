/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws V158 from `stage.html`: `node render.ts <folder> still <seconds...>` writes single frames, `source` the girl's recording, and `video` the
 * silent `picture.mp4`. Both read `times.json` (`film.py`) and FilmCraft's timeline (`cut.py`). Needs `NODE_PATH`
 * on the global Playwright and `FONT` on Archivo Black.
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
await page.route('http://stage.local/**', (route: any) => {
  const name = new URL(route.request().url()).pathname.slice(1);
  if (name === 'stage.html') return route.fulfill({ body: readFileSync(new URL('stage.html', import.meta.url)), contentType: 'text/html' });
  if (name === 'font.ttf') return route.fulfill({ body: readFileSync(process.env.FONT ?? ''), contentType: 'font/ttf' });
  return route.fulfill({ body: readFileSync(join(folder, name)), contentType: name.endsWith('.png') ? 'image/png' : 'image/jpeg' });
});
await page.goto('http://stage.local/stage.html');
await page.addStyleTag({ content: '@font-face{font-family:"Archivo Black";src:url(/font.ttf)}' });
await page.evaluate(async () => (globalThis as any).document.fonts.load('34px "Archivo Black"'));
const url = async (code: string): Promise<Buffer> => Buffer.from((await page.evaluate(code) as string).split(',')[1] ?? '', 'base64');
{
  const data = JSON.parse(readFileSync(join(folder, 'times.json'), 'utf8')) as { end: number; shots: string[] };
  /* The recording is what FilmCraft's pictures are taken of, so they do not exist yet. */
  if (mode === 'source') data.shots = [];
  await page.evaluate(async (d: unknown) => (globalThis as any).load(d), data);
  const shot = (t: number): Promise<Buffer> => url(`(window.frame(${t}), document.getElementById('c').toDataURL('image/jpeg', .95))`);
  if (mode === 'source') {
    const encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '1', '-i', '-', '-vf', 'crop=1080:840:0:0,scale=540:420', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', join(folder, 'beans.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let n = 0; n < 5400; n++) {
      const frame = await url(`(window.source(${n}), document.getElementById('c').toDataURL('image/jpeg', .9))`);
      if (!encoder.stdin.write(frame)) await new Promise((r) => encoder.stdin.once('drain', r));
    }
    encoder.stdin.end();
    await new Promise((r) => encoder.on('close', r));
  } else if (mode === 'still') {
    for (const t of rest) writeFileSync(join(folder, `f${t}.jpg`), await shot(Number(t)));
  } else {
    const encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', join(folder, 'picture.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let n = 0; n < Math.round(data.end * 30); n++) {
      if (!encoder.stdin.write(await shot(n / 30))) await new Promise((r) => encoder.stdin.once('drain', r));
    }
    encoder.stdin.end();
    await new Promise((r) => encoder.on('close', r));
  }
}
await browser.close();
