/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * `moody-blood look`: the built page opened as Moody shows it, landscape and as a phone, stepped to chosen seconds
 * with a chosen sound and written as pictures, with whatever went wrong. It asks nothing of a page but
 * `window.__moody`, so it looks at every kind of scene. Rendering here is in software, so it says how a scene looks
 * and nothing about how fast it runs: the clock is frozen, the seconds before each picture are stepped at the
 * lowest tier and a small scale, and the picture itself is drawn at the view's own tier.
 * @module
 */

import { mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { type Screen, launch, show } from './browser.ts';
import { content, decode } from './png.ts';

/** What `look` was asked for. */
export interface Looking {
    /** Scene seconds to picture, ascending. */
    at: number[];
    sound: 'beat' | 'quiet' | 'sweep';
    out: string;
    /** Seconds between the frames stepped to reach a picture. */
    stride: number;
}

/** A view and the tier its pictures are drawn at. */
interface View {
    name: string;
    screen: Screen;
    tier: number;
}

const VIEWS: View[] = [
    { name: 'landscape', screen: { viewport: { width: 1280, height: 720 } }, tier: 2 },
    { name: 'phone', screen: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }, tier: 1 },
];

/**
 * Pictures a page in one view, in a browser of its own: a browser draws all its pages on one thread, so two views
 * in one browser would wait for each other.
 * @param html The page.
 * @param view The view.
 * @param looking What to picture.
 * @returns The problems found, each opening with the view's name.
 */
async function pictured(html: string, view: View, looking: Looking): Promise<string[]> {
    const browser = await launch();
    const all: string[] = [];
    try {
        const context = await browser.newContext(view.screen);
        const page = await context.newPage();
        const problems: string[] = [];
        const frame = await show(page, html, problems);
        await frame.waitForFunction(() => window.__moody?.ready === true || (window.__moody?.problems.length ?? 0) > 0,
            undefined, { timeout: 60000 }).catch(() => problems.push('no frame was drawn within a minute'));
        await frame.evaluate((sound) => {
            window.__moody?.setSound(sound);
            const bar = document.getElementById('bar');
            if (bar !== null) bar.style.display = 'none';
        }, looking.sound);
        let time = 0;
        for (const second of looking.at) {
            const started = Date.now();
            const lead = Math.max(0, second - time - 0.1);
            if (lead > 0) {
                await frame.evaluate(({ seconds, stride }) => {
                    window.__moody?.setTier(0, 0.25);
                    window.__moody?.step(seconds, stride);
                }, { seconds: lead, stride: looking.stride });
            }
            const cost = await frame.evaluate(({ tier, seconds }) => {
                window.__moody?.setTier(tier, 1);
                const gl = document.querySelector('canvas')?.getContext('webgl2');
                const wait = (): void => { gl?.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); };
                window.__moody?.step(seconds / 2, seconds / 2);
                wait();
                const before = performance.now();
                window.__moody?.step(seconds / 2, seconds / 2);
                wait();
                return performance.now() - before;
            }, { tier: view.tier, seconds: Math.max(0.02, second - time - lead) });
            time = second;
            const name = `${view.name}-${second}s.png`;
            const shot = await page.screenshot({ path: join(looking.out, name), timeout: 60000 });
            const seen = content(decode(shot));
            if (seen.brightest < 12) problems.push(`${name}: the picture is black`);
            else if (seen.flat > 0.999) problems.push(`${name}: the picture is a single color`);
            console.log(`${join(looking.out, name)}  tier ${view.tier}, ${Math.round(cost)} ms a frame in software, `
                + `${((Date.now() - started) / 1000).toFixed(1)} s to reach`);
        }
        const found = await frame.evaluate(() => ({ problems: window.__moody?.problems ?? [], gpu: window.__moody?.gpu ?? '' }));
        for (const text of new Set([...found.problems, ...problems])) all.push(`${view.name}: ${text}`);
        console.log(`${view.name}: drawn by ${found.gpu || 'an unnamed renderer'}`);
        await context.close();
    } finally {
        await browser.close();
    }
    return all;
}

/**
 * Looks at a built page in every view at once.
 * @param file The page.
 * @param looking What to picture.
 * @returns The problems found, empty when there are none.
 */
export async function look(file: string, looking: Looking): Promise<string[]> {
    const html = readFileSync(file, 'utf8');
    mkdirSync(looking.out, { recursive: true });
    return (await Promise.all(VIEWS.map((view) => pictured(html, view, looking)))).flat();
}
