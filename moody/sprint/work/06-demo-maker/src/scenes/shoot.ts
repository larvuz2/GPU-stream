/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Photographs a scene frame by frame: `node shoot.ts <frames folder> <seconds> [synth|keys]`, with
 * `NODE_PATH` on the global Playwright.
 * @module
 */
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [folder = '', seconds = '15', scene = 'synth'] = process.argv.slice(2);
mkdirSync(folder, { recursive: true });
const notes: unknown = JSON.parse(readFileSync(join(import.meta.dirname, 'notes.json'), 'utf8'));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
await page.goto(`file://${join(import.meta.dirname, `${scene}.html`)}`);
for (let n = 0; n < Math.round(Number(seconds) * 30); n++) {
  await page.evaluate(`draw(${String(n / 30)}, ${JSON.stringify(notes)})`);
  await page.screenshot({ path: join(folder, `f${String(n).padStart(4, '0')}.png`) });
}
await browser.close();
