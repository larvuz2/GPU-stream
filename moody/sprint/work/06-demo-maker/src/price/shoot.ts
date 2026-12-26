/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Photographs the studio's own take card in demo mode (`?demo=take`) for V38: unfolded to its price at
 * the ten seconds the demo writes, and again with the Length control set to five. The page is a phone's
 * width, so the card's text is large in the video. Nothing is pressed that makes a video.
 *
 * `node shoot.ts <folder> <demo url>`, with `NODE_PATH` on the global Playwright. The one edit made to
 * the page is taking the model's name off the card, as the ad names no model. `boxes.json` holds the
 * places, in CSS pixels of each picture, that the ad's cursor and close-ups use.
 * @module
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [folder = '', url = 'http://localhost:5199/app/?demo=take'] = process.argv.slice(2);
mkdirSync(folder, { recursive: true });
const browser = await chromium.launch();
// Tall, so that no card is clipped by the chat's own scrolling.
const page = await browser.newPage({ viewport: { width: 320, height: 3600 }, deviceScaleFactor: 5 });
const boxes: Record<string, unknown> = {};

/** Takes the model's name off the card: its summary line and its Model control. */
async function unname(): Promise<void> {
  await page.addStyleTag({ content: '.take-specs > :has(select[aria-label="Model"]), .take-specs > label:nth-child(2) { display: none !important; }' });
  await page.evaluate(`for (const line of document.querySelectorAll('.take-made')) {
    for (const node of line.childNodes) {
      if (node.nodeType === 3) node.textContent = node.textContent.replace(/, made with [^.]*(\\.\\d[^.]*)*\\./, '.');
    }
  }`);
}

/** Pictures an element and records where the parts named stand within it. */
async function shot(name: string, selector: string, parts: Record<string, string> = {}): Promise<void> {
  const element = page.locator(selector).first();
  await page.mouse.move(0, 0);
  await page.waitForTimeout(500);
  // A clip of the page: an element screenshot lets the chat scroll under a tall card as it is taken.
  const base = await element.boundingBox();
  await page.screenshot({ path: join(folder, `${name}.png`), clip: base, animations: 'disabled' });
  const found: Record<string, unknown> = { '': { width: base.width, height: base.height } };
  for (const [key, part] of Object.entries(parts)) {
    const box = await page.locator(part).first().boundingBox();
    found[key] = { x: box.x - base.x, y: box.y - base.y, width: box.width, height: box.height };
  }
  boxes[name] = found;
}

await page.goto(url);
await page.locator('.take-card').waitFor();
await page.waitForTimeout(3000);
await page.getByRole('button', { name: /View details/ }).click();
await page.waitForTimeout(1500);
// The written prompt is folded away, as its own heading does, so the price stands closer to the length.
await page.getByText('The full prompt').click();
await page.waitForTimeout(800);
const length = page.locator('.take-card select[aria-label="Length"]');
const parts = {
  length: '.take-card select[aria-label="Length"]',
  generate: '.take-card .take-actions .btn-primary',
  summary: '.take-card .take-made',
};
for (const seconds of ['10', '5']) {
  await length.selectOption(seconds);
  await page.waitForTimeout(2000);
  await unname();
  await shot(`at${seconds}`, '.take-card', parts);
}
writeFileSync(join(folder, 'boxes.json'), JSON.stringify(boxes, null, 1));
await browser.close();
