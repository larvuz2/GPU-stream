/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Renders V38's picture from `stage.html`: `node render.ts <captures folder> <frames folder> [times]`,
 * with `NODE_PATH` on the global Playwright. `times`, comma separated, writes those stills alone.
 * @module
 */
import { copyFileSync, mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [shots = '', frames = '', times = ''] = process.argv.slice(2);
const media = join(import.meta.dirname, '../../../../../web/public/media');
mkdirSync(frames, { recursive: true });
copyFileSync(join(import.meta.dirname, 'stage.html'), join(shots, 'stage.html'));
copyFileSync(join(media, 'character-mara.webp'), join(shots, 'mara.webp'));
copyFileSync(join(media, 'discipline-architecture.webp'), join(shots, 'house.webp'));
const boxes: unknown = JSON.parse(readFileSync(join(shots, 'boxes.json'), 'utf8'));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 432, height: 768 }, deviceScaleFactor: 2.5 });
await page.goto(`file://${join(shots, 'stage.html')}`);
await page.evaluate(`load(${JSON.stringify(boxes)})`);
const wanted = times ? times.split(',').map(Number) : Array.from({ length: 615 }, (_, n) => n / 30);
for (const [n, t] of wanted.entries()) {
  await page.evaluate(`seek(${String(t)})`);
  await page.screenshot({ path: join(frames, `f${String(n).padStart(4, '0')}.png`) });
}
await browser.close();
