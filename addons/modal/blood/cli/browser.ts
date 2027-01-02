/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The browser a check drives. Playwright is taken from Node where it is installed, else from the driver the Python
 * package carries, which is the same library; the browser is `CHROME`, else the image's Chrome, else Playwright's
 * own. The page is served as Moody shows it: in a frame sandboxed with `allow-scripts` alone, under Moody's content
 * security policy.
 * @module
 */

import { execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';

/** The policy Moody serves a page under. */
export const POLICY = "default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'unsafe-inline'; "
    + 'img-src data: blob: https: http:; media-src data: blob: https: http:; font-src data:';

const OUTER = 'https://moody.test/';
const INNER = 'https://scene.test/';
const IMAGE_CHROME = '/opt/hyperframes/chrome/chrome';
const FLAGS = [
    '--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
];

/** The part of Playwright's frame a check uses. */
export interface Frame {
    evaluate<R, A>(body: (arg: A) => R | Promise<R>, arg: A): Promise<R>;
    evaluate<R>(body: () => R | Promise<R>): Promise<R>;
    waitForFunction(body: () => unknown, arg: undefined, options: { timeout: number }): Promise<unknown>;
    click(selector: string): Promise<void>;
    setInputFiles(selector: string, file: { name: string; mimeType: string; buffer: Buffer }): Promise<void>;
}

/** The part of Playwright's page a check uses. */
export interface Page {
    on(event: 'console', listener: (message: { type(): string; text(): string }) => void): void;
    on(event: 'pageerror', listener: (error: Error) => void): void;
    addInitScript(script: string): Promise<void>;
    route(url: string, handler: (route: Route) => Promise<void>): Promise<void>;
    goto(url: string): Promise<unknown>;
    frames(): Frame[];
    screenshot(options?: { path?: string; timeout?: number }): Promise<Buffer>;
    mouse: { move(x: number, y: number): Promise<void>; click(x: number, y: number): Promise<void> };
    keyboard: { press(key: string): Promise<void> };
    waitForTimeout(ms: number): Promise<void>;
}

/** A request being answered. */
interface Route {
    fulfill(response: { contentType: string; body: string | Buffer; headers?: Record<string, string> }): Promise<void>;
}

/** How a view's screen and pointer are. */
export interface Screen {
    viewport: { width: number; height: number };
    deviceScaleFactor?: number;
    isMobile?: boolean;
    hasTouch?: boolean;
    reducedMotion?: 'reduce' | 'no-preference';
}

/** The part of Playwright's browser a check uses. */
export interface Browser {
    newContext(screen: Screen): Promise<{ newPage(): Promise<Page>; close(): Promise<void> }>;
    close(): Promise<void>;
}

/** Playwright's entry point, as far as a check uses it. */
interface Playwright {
    chromium: { launch(options: { executablePath?: string; args: string[] }): Promise<Browser> };
}

/** Whether a module looks like Playwright. */
function isPlaywright(value: unknown): value is Playwright {
    return typeof value === 'object' && value !== null && 'chromium' in value;
}

/** Where the Python package's driver is, or empty without the package. */
function pythonDriver(): string {
    try {
        const script = 'import os, playwright; print(os.path.dirname(playwright.__file__))';
        const found = execFileSync('python3', ['-c', script], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
        return `${found.trim()}/driver/package`;
    } catch {
        return '';
    }
}

/**
 * Finds Playwright.
 * @returns It, or null where neither Node nor Python has it.
 */
export function playwright(): Playwright | null {
    const require = createRequire(import.meta.url);
    for (const place of ['playwright', 'playwright-core', '/opt/node-tools/node_modules/playwright', pythonDriver()]) {
        if (place === '') continue;
        try {
            const found: unknown = require(place);
            if (isPlaywright(found)) return found;
        } catch {
            continue;
        }
    }
    return null;
}

/**
 * Starts the browser.
 * @param flags More command-line flags.
 * @returns It.
 * @throws {Error} When there is no Playwright or no browser.
 */
export async function launch(flags: string[] = []): Promise<Browser> {
    const found = playwright();
    if (found === null) throw new Error('Playwright is not installed for Node or Python');
    const chrome = process.env['CHROME'] ?? (existsSync(IMAGE_CHROME) ? IMAGE_CHROME : undefined);
    return found.chromium.launch({ args: [...FLAGS, ...flags], ...(chrome === undefined ? {} : { executablePath: chrome }) });
}

/**
 * Opens a page as Moody shows it.
 * @param page A new page.
 * @param html The scene's page.
 * @param problems Takes console errors and uncaught errors.
 * @param options `live` leaves the clock running, else it is frozen; `framed` false serves the page on its own.
 * @returns The frame the scene runs in.
 * @throws {Error} When the page's script never starts.
 */
export async function show(
    page: Page, html: string, problems: string[], options: { live?: boolean; framed?: boolean } = {},
): Promise<Frame> {
    page.on('console', (message) => { if (message.type() === 'error') problems.push(message.text()); });
    page.on('pageerror', (error) => { problems.push(error.message); });
    if (options.live !== true) await page.addInitScript('window.__moodyFreeze = true');
    await page.route(INNER, async (route) => {
        await route.fulfill({ contentType: 'text/html', body: html, headers: { 'content-security-policy': POLICY } });
    });
    await page.route(OUTER, async (route) => {
        await route.fulfill({
            contentType: 'text/html',
            body: '<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">'
                + '<style>html,body{margin:0;height:100%}iframe{display:block;border:0;width:100%;height:100%}</style>'
                + `<iframe sandbox="allow-scripts" allow="autoplay" src="${INNER}"></iframe>`,
        });
    });
    const framed = options.framed !== false;
    await page.goto(framed ? OUTER : INNER);
    for (let tries = 0; tries < 200; tries += 1) {
        const frame = page.frames()[framed ? 1 : 0];
        if (frame !== undefined) {
            const there = await frame.evaluate(() => window.__moody !== undefined).catch(() => false);
            if (there) return frame;
        }
        await page.waitForTimeout(50);
    }
    throw new Error('the page did not start its script');
}
