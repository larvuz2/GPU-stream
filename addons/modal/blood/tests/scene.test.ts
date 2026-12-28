/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The wire's test scene built by the installed commands and opened as Moody shows a page: in a frame sandboxed with
 * `allow-scripts` under Moody's policy. The kit is copied to a temporary folder first, as an installation is, with
 * the test scene as a template. The scene draws a bar along the bottom as long as its sound is loud, which is how a
 * check sees the samples arrive. Needs the Blood compiler and a browser.
 * @module
 */

import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { type Browser, type Frame, type Page, type Screen, launch, show } from '../cli/browser.ts';
import { type Picture, content, decode } from '../cli/png.ts';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const LANDSCAPE: Screen = { viewport: { width: 640, height: 360 } };
const PHONE: Screen = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const work = mkdtempSync(join(tmpdir(), 'moody-blood-'));
const tool = join(work, 'kit', 'moody-blood');
let browser: Browser;
let html = '';

/** Runs the installed command in the temporary folder. */
function command(...args: string[]): string {
    return execFileSync(tool, args, { cwd: work, encoding: 'utf8' });
}

before(async () => {
    cpSync(ROOT, join(work, 'kit'), { recursive: true });
    cpSync(join(ROOT, 'tests', 'fixture'), join(work, 'kit', 'templates', 'wire'), { recursive: true });
    execFileSync('chmod', ['-R', 'a-w', join(work, 'kit')]);
    command('new', 'wire', '--from', 'wire');
    for (const file of ['scene/scene.blood', 'kit/moody/gl.blood']) {
        assert.ok((statSync(join(work, 'scenes', 'wire', file)).mode & 0o200) !== 0, `${file} is read-only`);
    }
    command('check', 'wire');
    command('build', 'wire');
    html = readFileSync(join(work, 'scenes', 'wire', 'dist', 'index.html'), 'utf8');
    browser = await launch();
});

after(async () => {
    await browser.close();
    execFileSync('chmod', ['-R', 'u+w', work]);
    rmSync(work, { recursive: true, force: true });
});

/** What a test does with an open page. */
interface Open {
    page: Page;
    frame: Frame;
    problems: string[];
}

/** Opens `source` on a screen, hands it to `body` once it has drawn or failed, and closes it. */
async function open(
    screen: Screen, body: (opened: Open) => Promise<void>,
    options: { live?: boolean; source?: string; prepare?: (page: Page) => Promise<void> } = {},
): Promise<void> {
    const context = await browser.newContext(screen);
    try {
        const page = await context.newPage();
        await options.prepare?.(page);
        const problems: string[] = [];
        const frame = await show(page, options.source ?? html, problems, { live: options.live ?? false });
        await frame.waitForFunction(() => window.__moody?.ready === true || (window.__moody?.problems.length ?? 0) > 0,
            undefined, { timeout: 30000 });
        await body({ page, frame, problems });
    } finally {
        await context.close();
    }
}

/** The page's problems. */
function reported(frame: Frame): Promise<string[]> {
    return frame.evaluate(() => window.__moody?.problems ?? []);
}

/** The screen as a picture. */
async function picture(page: Page): Promise<Picture> {
    return decode(await page.screenshot());
}

/** The width in pixels of the green bar along the bottom. */
function bar(shot: Picture): number {
    const row = (shot.height - 3) * shot.width * shot.channels;
    let x = 0;
    while (x < shot.width) {
        const at = row + x * shot.channels;
        if ((shot.pixels[at] ?? 0) > 180 || (shot.pixels[at + 1] ?? 0) < 200) break;
        x += 1;
    }
    return x;
}

/** Steps the frozen clock and hides the controls, which would cover the picture. */
async function step(frame: Frame, seconds: number, sound: 'beat' | 'quiet' | null = null): Promise<void> {
    await frame.evaluate(({ by, heard }) => {
        const controls = document.getElementById('bar');
        if (controls !== null) controls.style.display = 'none';
        if (heard !== null) window.__moody?.setSound(heard);
        window.__moody?.step(by, 0.05);
    }, { by: seconds, heard: sound });
}

/** Waits until the bar shows that sound is heard. */
async function heard(page: Page): Promise<void> {
    const deadline = Date.now() + 15000;
    while (bar(await picture(page)) < 8) {
        assert.ok(Date.now() < deadline, 'no sound reached the module');
        await page.waitForTimeout(100);
    }
}

/** A second of a 220 Hz tone as a WAV file. */
function tone(): Buffer {
    const rate = 48000;
    const file = Buffer.alloc(44 + rate * 2);
    file.write('RIFF', 0);
    file.writeUInt32LE(36 + rate * 2, 4);
    file.write('WAVEfmt ', 8);
    file.writeUInt32LE(16, 16);
    file.writeUInt16LE(1, 20);
    file.writeUInt16LE(1, 22);
    file.writeUInt32LE(rate, 24);
    file.writeUInt32LE(rate * 2, 28);
    file.writeUInt16LE(2, 32);
    file.writeUInt16LE(16, 34);
    file.write('data', 36);
    file.writeUInt32LE(rate * 2, 40);
    for (let i = 0; i < rate; i += 1) file.writeInt16LE(Math.round(16000 * Math.sin((2 * Math.PI * 220 * i) / rate)), 44 + i * 2);
    return file;
}

for (const [name, screen] of [['landscape', LANDSCAPE], ['phone', PHONE]] as const) {
    test(`every command of the wire draws a picture under the policy, ${name}`, async () => {
        await open(screen, async ({ page, frame, problems }) => {
            await step(frame, 1, 'beat');
            const seen = content(await picture(page));
            assert.ok(seen.brightest > 120 && seen.flat < 0.98, JSON.stringify(seen));
            assert.deepEqual(await reported(frame), []);
            assert.deepEqual(problems, []);
        });
    });
}

test('a lost context comes back and draws the same picture', async () => {
    await open(LANDSCAPE, async ({ page, frame }) => {
        await step(frame, 1, 'beat');
        const first = await picture(page);
        await frame.evaluate(async () => {
            const canvas = document.querySelector('canvas');
            const lose = canvas?.getContext('webgl2')?.getExtension('WEBGL_lose_context');
            const next = (name: string): Promise<unknown> => new Promise((done) => { canvas?.addEventListener(name, done, { once: true }); });
            const lost = next('webglcontextlost');
            lose?.loseContext();
            await lost;
            await new Promise((done) => { setTimeout(done, 100); });
            const restored = next('webglcontextrestored');
            lose?.restoreContext();
            await restored;
        });
        await step(frame, 0);
        assert.deepEqual(content(await picture(page)), content(first));
        assert.ok(Buffer.from((await picture(page)).pixels).equals(Buffer.from(first.pixels)), 'the picture changed');
        assert.deepEqual(await reported(frame), []);
    });
});

test('the samples a scene is given reach the module', async () => {
    await open(LANDSCAPE, async ({ page, frame }) => {
        await step(frame, 0.55, 'beat');
        assert.ok(bar(await picture(page)) > 20);
        await step(frame, 0.1, 'quiet');
        assert.equal(bar(await picture(page)), 0);
    });
});

test('a press plays the built-in loop where the scene brings no sound', async () => {
    await open(LANDSCAPE, async ({ page, frame }) => {
        assert.equal(bar(await picture(page)), 0);
        await frame.click('#play');
        await heard(page);
        assert.deepEqual(await reported(frame), []);
    }, { live: true });
});

test('a file the person picks is heard in the sandbox', async () => {
    await open(LANDSCAPE, async ({ page, frame }) => {
        await frame.setInputFiles('#pick', { name: 'tone.wav', mimeType: 'audio/wav', buffer: tone() });
        await heard(page);
        assert.deepEqual(await reported(frame), []);
    }, { live: true });
});

test('the scene\'s own sound is heard from the address Moody gives it', async () => {
    const source = html.replace('"media":null', '"media":"https://media.test/tone.wav"');
    await open(LANDSCAPE, async ({ page, frame }) => {
        await frame.click('#play');
        await heard(page);
        assert.deepEqual(await reported(frame), []);
    }, {
        live: true,
        source,
        prepare: (page) => page.route('https://media.test/**', (route) => route.fulfill({
            contentType: 'audio/wav', body: tone(), headers: { 'access-control-allow-origin': '*' },
        })),
    });
});

test('a sound that was given no address gives way to the loop', async () => {
    const source = html.replace('"media":null', '"media":"moody-media://song"');
    await open(LANDSCAPE, async ({ page, frame }) => {
        await frame.click('#play');
        await heard(page);
        assert.match((await reported(frame)).join(), /built-in loop/);
    }, { live: true, source });
});

test('a hidden or off-screen page draws nothing', async () => {
    await open(LANDSCAPE, async ({ page, frame }) => {
        const frames = (): Promise<number> => frame.evaluate(() => window.__moody?.frames ?? 0);
        const still = async (): Promise<boolean> => {
            await page.waitForTimeout(300);
            const at = await frames();
            await page.waitForTimeout(600);
            return await frames() === at;
        };
        const hide = (hidden: boolean): Promise<void> => frame.evaluate((value) => {
            Object.defineProperty(document, 'hidden', { configurable: true, get: () => value });
            document.dispatchEvent(new Event('visibilitychange'));
        }, hidden);
        assert.equal(await still(), false);
        await hide(true);
        assert.equal(await still(), true);
        await hide(false);
        assert.equal(await still(), false);
        await frame.evaluate(() => { (document.querySelector('canvas') ?? document.body).style.transform = 'translateY(-200%)'; });
        assert.equal(await still(), true);
    }, { live: true });
});

/** Opens a page whose browser lacks or breaks something and returns the sentence it shows. */
async function sentence(script: string): Promise<string> {
    let said = '';
    await open(LANDSCAPE, async ({ frame }) => {
        said = await frame.evaluate(() => document.getElementById('say')?.textContent ?? '');
        assert.ok((await reported(frame)).length > 0);
    }, { prepare: (page) => page.addInitScript(script) });
    return said;
}

test('a browser without WebGL2 is told so in a sentence', async () => {
    assert.equal(await sentence('HTMLCanvasElement.prototype.getContext = () => null;'), 'This scene needs a newer browser to be shown.');
});

test('a shader that does not compile is a sentence for the visitor and a line for the maker', async () => {
    assert.equal(await sentence('WebGL2RenderingContext.prototype.getShaderParameter = () => false;'),
        'This scene could not be drawn on this device.');
});

test('a trap in the module stops the scene with a sentence', async () => {
    const script = `const real = WebAssembly.instantiate;
        WebAssembly.instantiate = async (...args) => {
            const { instance } = await real(...args);
            const exports = { ...instance.exports, moody_frame: () => { throw new WebAssembly.RuntimeError('unreachable'); } };
            return { instance: { exports } };
        };`;
    assert.equal(await sentence(script), 'The scene stopped. Reload the page to start it again.');
});

test('a compile error names the file and line', () => {
    const file = join(work, 'scenes', 'wire', 'scene', 'scene.blood');
    const source = readFileSync(file, 'utf8');
    writeFileSync(file, `${source}\npub fn broken() -> u32 { nothing }\n`);
    const result = spawnSync(tool, ['check', 'wire'], { cwd: work, encoding: 'utf8' });
    writeFileSync(file, source);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /scenes\/wire\/scene\/scene\.blood:\d+:\d+/);
});

test('look pictures both views and finds nothing wrong', () => {
    const said = command('look', 'wire', '--at', '1');
    assert.match(said, /landscape-1s\.png/);
    assert.match(said, /phone-1s\.png/);
    assert.match(said, /no problems/);
});
