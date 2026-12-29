/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * No template flashes. Each is built and stepped through five seconds at 60 frames a second, at a tiny size, with the
 * built-in beat and with the worst a sound can do to it (full-scale square clicks, 3 to 8 a second), and the relative
 * luminance of every picture point is followed. A change of a tenth or more is one half of a flash where the darker
 * side is under 0.8, and two opposing halves are one flash (WCAG 2.3.1). The bound is three flashes in any second
 * over a quarter of the picture, and over the picture's average. Needs the Blood compiler and a browser.
 * @module
 */

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { type Browser, type Screen, launch, show } from '../cli/browser.ts';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const TINY: Screen = { viewport: { width: 192, height: 108 } };
const TEMPLATES = ['pulse', 'product', 'landscape'];
/** Clicks a second; 0 stands for the built-in beat. */
const SOUNDS = [0, 3, 5, 8];
const work = mkdtempSync(join(tmpdir(), 'moody-blood-flash-'));
let browser: Browser;

/** A stand-in page that turns white and black every `FRAMES` frames, which proves the count can fail. */
const STROBE = `<!doctype html><canvas id="view" width="32" height="18"></canvas><script>
    const context = document.getElementById('view').getContext('2d');
    let frames = 0;
    window.__moody = { gpu: 'none', problems: [], setTier() {}, setSound() {}, step() {
        context.fillStyle = Math.floor(frames++ / 5) % 2 === 0 ? '#fff' : '#000';
        context.fillRect(0, 0, 32, 18);
    } };
</script>`;

/** Flashes in the worst second: over a quarter of the picture, and of its average luminance. */
interface Flashes {
    area: number;
    mean: number;
    /** The darkest and brightest average luminance seen. */
    low: number;
    high: number;
}

/** Steps a frozen page through five seconds of `clicks` a second and counts flashes, inside the page. */
async function measure(clicks: number): Promise<Flashes> {
    const RATE = 48000;
    const WIDE = 32;
    const HIGH = 18;
    const moody = window.__moody;
    const source = document.getElementById('view');
    const copy = document.createElement('canvas');
    copy.width = WIDE;
    copy.height = HIGH;
    const context = copy.getContext('2d', { willReadFrequently: true });
    if (moody === undefined || !(source instanceof HTMLCanvasElement) || context === null) throw new Error('no page');
    moody.setTier(1, 1);
    if (clicks === 0) {
        moody.setSound('beat');
    } else {
        const sound = new Float32Array(RATE);
        for (let k = 0; k < clicks; k += 1) {
            const start = Math.floor((k * RATE) / clicks);
            for (let i = 0; i < RATE * 0.04; i += 1) sound[start + i] = Math.floor((i * 120) / RATE) % 2 === 0 ? 1 : -1;
        }
        moody.setSound(sound);
    }
    const linear = (byte: number): number => {
        const c = byte / 255;
        return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    };
    /** One point's history: the extremes since its last change, which way that went, and when changes happened. */
    interface Track { low: number; high: number; way: number; at: number[] }
    const track = (): Track => ({ low: 2, high: -1, way: 0, at: [] });
    const follow = (t: Track, light: number, frame: number): void => {
        t.low = Math.min(t.low, light);
        t.high = Math.max(t.high, light);
        const rose = t.way <= 0 && light - t.low >= 0.1 && t.low < 0.8;
        const fell = t.way >= 0 && t.high - light >= 0.1 && light < 0.8;
        if (!rose && !fell) return;
        t.way = rose ? 1 : -1;
        t.low = light;
        t.high = light;
        t.at.push(frame);
    };
    const points = Array.from({ length: WIDE * HIGH }, track);
    const whole = track();
    let low = 1;
    let high = 0;
    for (let frame = 0; frame < 300; frame += 1) {
        moody.step(1 / 60, 1 / 60);
        context.drawImage(source, 0, 0, WIDE, HIGH);
        const { data } = context.getImageData(0, 0, WIDE, HIGH);
        let sum = 0;
        points.forEach((point, i) => {
            const at = i * 4;
            const light = 0.2126 * linear(data[at] ?? 0) + 0.7152 * linear(data[at + 1] ?? 0)
                + 0.0722 * linear(data[at + 2] ?? 0);
            sum += light;
            follow(point, light, frame);
        });
        const mean = sum / points.length;
        low = Math.min(low, mean);
        high = Math.max(high, mean);
        follow(whole, mean, frame);
    }
    const within = (t: Track, from: number): number => Math.floor(t.at.filter((f) => f >= from && f < from + 60).length / 2);
    let area = 0;
    let mean = 0;
    for (let from = 0; from <= 240; from += 1) {
        const counts = points.map((point) => within(point, from)).sort((a, b) => b - a);
        area = Math.max(area, counts[Math.ceil(counts.length / 4) - 1] ?? 0);
        mean = Math.max(mean, within(whole, from));
    }
    return { area, mean, low, high };
}

before(async () => {
    const tool = join(ROOT, 'moody-blood');
    for (const name of TEMPLATES) {
        execFileSync(tool, ['new', name, '--from', name], { cwd: work });
        execFileSync(tool, ['build', name], { cwd: work });
    }
    browser = await launch();
});

after(async () => {
    await browser.close();
    rmSync(work, { recursive: true, force: true });
});

test('a strobe is counted', async () => {
    const context = await browser.newContext(TINY);
    try {
        const frame = await show(await context.newPage(), STROBE, []);
        const found = await frame.evaluate(measure, 0);
        assert.equal(found.area, 6);
        assert.equal(found.mean, 6);
    } finally {
        await context.close();
    }
});

for (const name of TEMPLATES) {
    test(`${name} flashes no more than three times in a second`, async (t) => {
        const html = readFileSync(join(work, 'scenes', name, 'dist', 'index.html'), 'utf8');
        for (const clicks of SOUNDS) {
            const context = await browser.newContext(TINY);
            try {
                const page = await context.newPage();
                const problems: string[] = [];
                const frame = await show(page, html, problems);
                await frame.waitForFunction(() => window.__moody?.gpu !== '', undefined, { timeout: 30000 });
                const found = await frame.evaluate(measure, clicks);
                const sound = clicks === 0 ? 'the beat' : `${clicks} clicks a second`;
                t.diagnostic(`${sound}: ${found.area} over a quarter, ${found.mean} on average, `
                    + `mean luminance ${found.low.toFixed(3)} to ${found.high.toFixed(3)}`);
                assert.deepEqual(problems, []);
                assert.ok(found.high > 0.002, `${sound}: nothing was drawn`);
                assert.ok(found.area <= 3, `${sound}: ${found.area} flashes in a second over a quarter of the picture`);
                assert.ok(found.mean <= 3, `${sound}: the picture's average flashes ${found.mean} times in a second`);
            } finally {
                await context.close();
            }
        }
    });
}
