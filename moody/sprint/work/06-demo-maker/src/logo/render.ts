/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Renders V56's picture from `stage.html`: `node render.ts <voice words file> <frames folder> [times]`,
 * with `NODE_PATH` on the global Playwright. `times`, comma separated, writes those stills alone.
 * @module
 */
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [words = '', frames = '', times = ''] = process.argv.slice(2);
mkdirSync(frames, { recursive: true });
const said: unknown = JSON.parse(readFileSync(words, 'utf8'));
const list = typeof said === 'object' && said !== null && 'words' in said ? said.words : [];
const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
await page.goto(`file://${join(import.meta.dirname, 'stage.html')}`);
await page.evaluate(`load(${JSON.stringify(list)})`);
const wanted = times ? times.split(',').map(Number) : Array.from({ length: 570 }, (_, n) => n / 30);
for (const [n, t] of wanted.entries()) {
  await page.evaluate(`seek(${String(t)})`);
  await page.screenshot({ path: join(frames, `f${String(n).padStart(4, '0')}.png`) });
}
await browser.close();
