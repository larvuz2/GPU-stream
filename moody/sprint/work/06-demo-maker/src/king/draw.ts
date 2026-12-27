/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Has the real VectorCraft draw one head that is a king one way up and a cook the other, export it, turn it with
 * `object.rotate`, and picture its window at every fifth degree of the half turn:
 * `node draw.ts <output folder> <address of \`npm run dev\` in moody/web>`. Writes `head.png` (800x1000,
 * transparent) and `ui0.png`, `ui5.png`, ... `ui180.png`.
 *
 * Every feature has a second job half a turn round, about the page's middle (400, 500): the eyes stay eyes, the
 * brows become cheek lines, the forehead fold becomes a grin, and each nose is lined on its own lower side only.
 * @module
 */
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const { chromium } = createRequire(import.meta.url)('playwright');
const [dir = '', site = ''] = process.argv.slice(2);
const INK = '#2a1c28';

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 1000, height: 1000 }, deviceScaleFactor: 1.5 });
await page.route('**/__host', (route: any) => route.fulfill({ contentType: 'text/html', body: '<iframe src="/engines/vectorcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>' }));
await page.goto(`${site}/__host`);
await page.waitForFunction(() => (globalThis as any).frames[0].vectorcraft, null, { timeout: 90000 });
const run = async (command: string, params: object = {}): Promise<any> => JSON.parse(await page.evaluate(async ([c, p]: [string, object]) => {
  const v = await (globalThis as any).frames[0].vectorcraft.request('engine.execute', { command: c, params: p });
  return typeof v === 'string' ? v : JSON.stringify(v ?? null);
}, [command, params]));

await run('file.new', { name: 'king-and-cook', width: 800, height: 1000, units: 'Points' });
const ids: number[] = [];
async function shape(d: string, fill: string | null, weight = 9): Promise<void> {
  const { id } = await run('path.create', { d });
  await run('paint.setFill', fill ? { ids: [id], color: fill } : { ids: [id], none: true });
  if (weight) {
    await run('paint.setStroke', { ids: [id], color: INK });
    await run('stroke.set', { ids: [id], weight, cap: 'round', join: 'round' });
  } else await run('paint.setStroke', { ids: [id], none: true });
  ids.push(id);
}
const oval = (x: number, y: number, rx: number, ry: number): string =>
  `M ${x - rx} ${y} C ${x - rx} ${y - ry * 0.55} ${x - rx * 0.55} ${y - ry} ${x} ${y - ry} C ${x + rx * 0.55} ${y - ry} ${x + rx} ${y - ry * 0.55} ${x + rx} ${y} C ${x + rx} ${y + ry * 0.55} ${x + rx * 0.55} ${y + ry} ${x} ${y + ry} C ${x - rx * 0.55} ${y + ry} ${x - rx} ${y + ry * 0.55} ${x - rx} ${y} Z`;

// the crown, a pointed collar the other way round
await shape('M 205 300 L 165 95 L 285 200 L 400 70 L 515 200 L 635 95 L 595 300 Z', '#eeb42f', 11);
for (const x of [290, 400, 510]) await shape(oval(x, 255, 20, 20), '#d8413f', 6);
// ears
for (const x of [190, 610]) await shape(oval(x, 505, 40, 55), '#f0b48c');
// the beard, a cook's puffed hat the other way round
await shape('M 215 640 C 110 650 95 790 200 805 C 180 915 320 965 385 900 C 440 975 600 935 590 830 C 715 815 705 660 585 640 Z', '#fffdf6', 11);
for (const d of ['M 300 760 C 295 810 300 850 320 880', 'M 405 775 C 410 825 405 860 395 890', 'M 505 760 C 515 805 510 850 490 880']) await shape(d, null, 7);
await shape('M 215 285 C 180 390 180 560 215 665 L 585 665 C 620 560 620 390 585 285 Z', '#f0b48c', 11);
// each nose is lined on its own lower side, so the other reads as a knot between brows
await shape(oval(400, 425, 40, 34), '#e8906f', 0);
await shape('M 360 425 C 360 378 440 378 440 425', null, 9);
await shape(oval(400, 575, 48, 40), '#e8906f', 0);
await shape('M 352 575 C 352 630 448 630 448 575', null, 9);
for (const x of [300, 500]) {
  await shape(oval(x, 500, 40, 40), '#ffffff', 8);
  await shape(oval(x, 500, 17, 17), INK, 0);
}
// angry brows that are the cook's cheeks
await shape('M 232 408 C 262 420 312 432 345 462', null, 17);
await shape('M 568 408 C 538 420 488 432 455 462', null, 17);
// the forehead's fold, the cook's grin
await shape('M 268 352 C 320 310 480 310 532 352', null, 14);
await shape('M 255 335 L 282 368', null, 9);
await shape('M 545 335 L 518 368', null, 9);
// the king's sour mouth, a fold in the cook's forehead
await shape('M 345 690 C 375 668 425 668 455 690', null, 12);
// the mustache, the hat's band
await shape('M 225 668 C 260 615 350 618 400 645 C 450 618 540 615 575 668 C 520 650 450 660 400 668 C 350 660 280 650 225 668 Z', '#fffdf6', 9);

const out = await run('document.export', { format: 'png', artboard: 0, width: 1600, background: 'transparent' });
writeFileSync(`${dir}/head.png`, Buffer.from(out.dataBase64, 'base64'));
await run('object.group', { ids });
await run('view.fitAll');
await page.waitForTimeout(2500);
// The task bar lies over the page's lower edge and the handles over the face.
for (const toggle of ['window.taskBar', 'view.boundingBox', 'view.edges']) await run(toggle);
for (let angle = 0; angle <= 180; angle += 5) {
  if (angle) await run('object.rotate', { ids, angle: -5, origin: [400, 500] });
  await page.waitForTimeout(angle ? 250 : 900);
  await page.screenshot({ path: `${dir}/ui${angle}.png` });
}
await browser.close();
