/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Photographs the studio's own take card in demo mode (`?demo=take`) for V38: folded, unfolded to its
 * price, a word changed in the first shot, and the same card after a real reload of the page. Nothing
 * is pressed that makes a video.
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
const page = await browser.newPage({ viewport: { width: 392, height: 9000 }, deviceScaleFactor: 3 });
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

const details = page.getByRole('button', { name: /View details|Hide details/ });
await page.goto(url);
await page.locator('.take-card').waitFor();
await page.waitForTimeout(3000);
await unname();
const parts = { details: '.take-card .take-actions button >> nth=0', generate: '.take-card .take-actions .btn-primary' };
await shot('folded', '.take-card', parts);
const thumbs = page.locator('.take-shown img');
for (let n = 0; n < (await thumbs.count()); n++) {
  const src = await thumbs.nth(n).getAttribute('src');
  boxes[`picture${String(n)}`] = new URL(src, url).href;
}
const column = await page.locator('.take-card').boundingBox();
const said = await page.getByText('Here is the first shot').boundingBox();
const asked = await page.getByText('The boards are approved').boundingBox();
boxes['chat'] = { card: column, said, asked };
await page.screenshot({ path: join(folder, 'chat.png'), clip: { x: 0, y: asked.y - 24, width: 392, height: column.y - asked.y + 24 } });

await details.click();
await page.waitForTimeout(1500);
await unname();
await shot('open', '.take-card', { ...parts, price: '.take-card .btn-primary .take-price', hide: '.take-card .take-actions button >> nth=0' });

await page.getByRole('button', { name: /Shot 1/ }).first().click();
await page.waitForTimeout(800);
const field = await page.locator('.take-card textarea', { hasText: 'blue hour' }).first().elementHandle();
const before = await field.inputValue();
const [head = '', tail = ''] = before.split('blue hour');
const li = '.take-card li:has(textarea)';
await shot('shot-blue', li);
const typed = ['', 's', 'su', 'sun', 'sunr', 'sunri', 'sunris', 'sunrise'];
for (const [n, word] of typed.entries()) {
  await field.fill(head + word + tail);
  await shot(`type${String(n)}`, li);
}
await page.waitForTimeout(1500);
await details.click();
await page.waitForTimeout(800);
await unname();
await shot('closed', '.take-card', parts);

await page.reload();
await page.locator('.take-card').waitFor();
await page.waitForTimeout(3000);
await unname();
await shot('back', '.take-card', parts);
await details.click();
await page.waitForTimeout(1500);
await unname();
await shot('back-open', '.take-card', { ...parts, price: '.take-card .btn-primary .take-price', line: '.take-card li >> text=sunrise' });
writeFileSync(join(folder, 'boxes.json'), JSON.stringify(boxes, null, 1));
await browser.close();
