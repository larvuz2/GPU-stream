/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Has the real VectorCraft draw a circle and a square and blend them by its own menu:
 * `node draw.ts <folder> <address of \`npm run dev\` in moody/web>`. Writes `two.png` (before), `menu.png` (Object, Blend, Make open),
 * `made.png` (after the click), `five.png` (after 5 steps), and `art.svg`, the app's export of all seven shapes.
 *
 * The window is wide so that the fitted artboard is large and the selection's handles are small beside the shapes.
 *
 * The circle's four points lie where the square has its corners; at its top, bottom, and sides the steps come out
 * crooked. The app's canvas reads the pointer at twice the page's coordinates, hence the halved ones here.
 * @module
 */
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const { chromium } = createRequire(import.meta.url)('playwright');
const [folder = '', site = ''] = process.argv.slice(2);

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 2200, height: 800 }, deviceScaleFactor: 2 });
await page.route('**/__host', (r: any) => r.fulfill({ contentType: 'text/html', body: '<body style="margin:0"><iframe src="/engines/vectorcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>' }));
await page.goto(`${site}/__host`);
await page.waitForFunction(() => (globalThis as any).frames[0].vectorcraft, null, { timeout: 90000 });
const run = async (command: string, params: object = {}): Promise<any> => JSON.parse(await page.evaluate(async ([c, p]: [string, object]) => {
  const v = await (globalThis as any).frames[0].vectorcraft.request('engine.execute', { command: c, params: p });
  return typeof v === 'string' ? v : JSON.stringify(v ?? null);
}, [command, params]));
const wait = (ms: number): Promise<void> => page.waitForTimeout(ms);
const shot = (name: string): Promise<Buffer> => page.screenshot({ path: `${folder}/${name}.png` });
const click = async (x: number, y: number): Promise<void> => {
  await page.mouse.move(x, y);
  await wait(600);
  await page.mouse.down();
  await wait(150);
  await page.mouse.up();
  await wait(2000);
};

await run('file.new', { name: 'two', width: 1400, height: 500, units: 'Points' });
const [r, q] = [70, 70 * Math.SQRT1_2];
const c = q * 0.5523;
const round = await run('path.create', { d: `M ${150 - q} ${250 - q} C ${150 - q + c} ${250 - q - c} ${150 + q - c} ${250 - q - c} ${150 + q} ${250 - q} C ${150 + q + c} ${250 - q + c} ${150 + q + c} ${250 + q - c} ${150 + q} ${250 + q} C ${150 + q - c} ${250 + q + c} ${150 - q + c} ${250 + q + c} ${150 - q} ${250 + q} C ${150 - q - c} ${250 + q - c} ${150 - q - c} ${250 - q + c} ${150 - q} ${250 - q} Z` });
const square = await run('path.create', { d: `M ${1250 - r} ${250 - r} L ${1250 + r} ${250 - r} L ${1250 + r} ${250 + r} L ${1250 - r} ${250 + r} Z` });
for (const [id, color] of [[round.id, '#e4573d'], [square.id, '#2f6fbe']]) {
  await run('paint.setFill', { ids: [id], color });
  await run('paint.setStroke', { ids: [id], none: true });
}
await run('select.all');
for (const toggle of ['window.taskBar', 'view.boundingBox']) await run(toggle);
await run('view.fitAll');
await wait(2500);
await shot('two');
await click(148, 16);
await page.mouse.move(250, 200);
await page.mouse.wheel(0, 1350);
await wait(1500);
await page.mouse.move(153, 181);
await wait(2000);
await shot('menu');
await click(400, 181);
await shot('made');
await run('object.blend.options', { spacing: 'steps', steps: 5 });
await page.mouse.move(250, 350);
await wait(1500);
await shot('five');
const out = await run('document.export', { format: 'svg', artboard: 0 });
writeFileSync(`${folder}/art.svg`, Buffer.from(out.dataBase64, 'base64'));
await browser.close();
