/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws V104 from `stage.html`, a Three.js page: `node render.ts <folder> still <seconds...>` writes single frames,
 * `video` the silent `picture.mp4`, and `check` presses the page's keys and compares the crooked room's picture from
 * the spot with the plain room's. All read `times.json` (`film.py`). Needs `NODE_PATH` on the global Playwright, and
 * `npm ci` in `moody/web` for Three.js.
 * @module
 */
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [folder = '', mode = 'video', ...rest] = process.argv.slice(2);
const three = new URL('../../../../../web/node_modules/three/build/', import.meta.url);
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const data = JSON.parse(readFileSync(join(folder, 'times.json'), 'utf8')) as { T: { end: number } };

/** Opens the page, its query appended, with the film's clock loaded. */
async function open(query: string): Promise<any> {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', (error: Error) => console.error(error.message));
  await page.route('http://stage.local/**', (route: any) => {
    const name = new URL(route.request().url()).pathname.slice(1);
    if (name === 'stage.html') return route.fulfill({ body: readFileSync(new URL('stage.html', import.meta.url)), contentType: 'text/html' });
    return route.fulfill({ body: readFileSync(new URL(name, three)), contentType: 'text/javascript' });
  });
  await page.goto(`http://stage.local/stage.html${query}`);
  await page.waitForFunction('window.ready');
  await page.evaluate(async (d: unknown) => (globalThis as any).load(d), data);
  return page;
}
const shot = async (page: any, t: number): Promise<Buffer> =>
  Buffer.from((await page.evaluate(`window.shot(${t})`) as string).split(',')[1] ?? '', 'base64');

const page = await open('');
if (mode === 'still') {
  for (const t of rest) writeFileSync(join(folder, `f${t.padStart(5, '0')}.jpg`), await shot(page, Number(t)));
} else if (mode === 'check') {
  for (const [name, one] of [['crooked', page], ['plain', await open('?plain')]] as const) {
    await one.evaluate('window.bare()');
    writeFileSync(join(folder, `${name}.jpg`), await shot(one, 4.3));
  }
  for (let i = 0; i < 12; i++) await page.keyboard.press('ArrowRight');
  console.log('after 12 presses of the right arrow the viewer is at', await page.evaluate('window.walked()'));
} else {
  const encoder = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', join(folder, 'picture.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = 0; n < Math.round(data.T.end * 30); n++) {
    if (!encoder.stdin.write(await shot(page, n / 30))) await new Promise((r) => encoder.stdin.once('drain', r));
  }
  encoder.stdin.end();
  await new Promise((r) => encoder.on('close', r));
}
await browser.close();
