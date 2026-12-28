/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The four `three` templates built by the commands and opened as Moody shows a page, in a frame sandboxed with
 * `allow-scripts` under Moody's policy, which is also the proof that the compressed script runs there. Each builds
 * under the page limit, draws, and raises nothing; the product's swatch and hotspot answer a click. Needs the Blood
 * compiler, a browser, and three and esbuild on `NODE_PATH`.
 * @module
 */

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { type Browser, launch, show } from '../../cli/browser.ts';
import { PAGE_LIMIT } from '../../cli/page.ts';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const work = mkdtempSync(join(tmpdir(), 'blood-three-'));
let browser: Browser;

before(async () => { browser = await launch(); });

after(async () => {
    await browser.close();
    rmSync(work, { recursive: true, force: true });
});

/** Makes and builds a scene from a template; returns its page. */
function built(template: string): string {
    const tool = join(ROOT, 'moody-blood');
    execFileSync(tool, ['new', template, '--from', template], { cwd: work });
    execFileSync(tool, ['build', template], { cwd: work });
    const file = join(work, 'scenes', template, 'dist', 'index.html');
    assert.ok(statSync(file).size <= PAGE_LIMIT, `${template} is over the page limit`);
    return readFileSync(file, 'utf8');
}

for (const template of ['three', 'three-particles', 'three-physics', 'three-product']) {
    test(`${template} runs in Moody's frame`, async () => {
        const html = built(template);
        const context = await browser.newContext({ viewport: { width: 640, height: 360 } });
        try {
            const page = await context.newPage();
            const problems: string[] = [];
            const frame = await show(page, html, problems, { live: true });
            await frame.waitForFunction(() => (window.__moody?.frames ?? 0) >= 3, undefined, { timeout: 120000 });
            if (template === 'three-product') {
                await frame.click('.picks button[aria-label="Graphite"]');
                // The turntable never rests, so the spot is pressed where it is rather than waited on to hold still.
                await frame.evaluate(() => { document.querySelector<HTMLElement>('.spot[aria-label="Knit shell"]')?.click(); });
                await frame.waitForFunction(
                    () => document.querySelector('.note:not(.away)')?.textContent?.startsWith('Knit shell') === true
                        && document.querySelector('.picks span')?.textContent === 'Graphite', undefined, { timeout: 60000 });
                if (process.env['SHOT'] !== undefined) {
                    await page.waitForTimeout(3000);
                    await page.screenshot({ path: process.env['SHOT'], timeout: 60000 });
                }
            }
            assert.deepEqual(await frame.evaluate(() => window.__moody?.problems ?? []), []);
            assert.deepEqual(problems, []);
        } finally {
            await context.close();
        }
    });
}
