/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Photographs the studio's demo for the three stills of D01 that are pages of the site: `node shoot.ts
 * <folder> [app url]`, with `NODE_PATH` on the global Playwright, at 1600 CSS pixels wide and 1000 high
 * (`storyboard` less), twice the density. Each scene is a signed-out demo of fixtures, so no account's data is in a picture. The
 * fourth, FilmCraft, is the program itself (`filmcraft.sh`), since the demo only draws a stand-in for it.
 *
 * - `editor`: `?demo=timeline`, the movie's timeline beside the chat.
 * - `directions`: `?demo=movie`, its questions answered with their recommendations up to the card that
 *   offers art styles.
 * - `storyboard`: `?demo=viewer`, the storyboard's panels on their card, with the side panel closed so
 *   the drawn FilmCraft in it stays out, in a window short enough that the card above, whose demo picture
 *   is one painting and not the sixteen panels its caption names, is scrolled off.
 * @module
 */
import { mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [folder = '', url = 'http://localhost:5199/app/'] = process.argv.slice(2);
mkdirSync(folder, { recursive: true });
const browser = await chromium.launch();

/** Opens a demo scene, lets `act` move through it, and writes its picture. */
async function still(name: string, scene: string, act: (page: any) => Promise<void>, height = 1000): Promise<void> {
  const page = await browser.newPage({ viewport: { width: 1600, height }, deviceScaleFactor: 2, colorScheme: 'dark' });
  await page.goto(`${url}?demo=${scene}`);
  await page.waitForTimeout(7000);
  await act(page);
  await page.mouse.move(0, 0);
  await page.waitForTimeout(1000);
  await page.screenshot({ path: join(folder, `${name}.png`) });
  await page.close();
}

await still('editor', 'timeline', async () => {});
await still('directions', 'movie', async (page) => {
  const box = page.locator('textarea').last();
  await box.fill("let's create a movie");
  await page.getByRole('button', { name: /^Send/ }).click();
  for (let answered = 0; answered < 2; answered++) {
    await page.waitForTimeout(10_000);
    await box.click();
    await page.keyboard.press('Enter');
  }
  await page.getByRole('button', { name: 'Go with this style' }).waitFor();
  await page.waitForTimeout(3000);
});
await still('storyboard', 'viewer', async (page) => {
  await page.locator('header button[aria-expanded="true"], header button[aria-pressed="true"]').last().click();
  await page.waitForTimeout(2000);
}, 736);
await browser.close();
