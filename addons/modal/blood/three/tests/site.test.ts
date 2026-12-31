/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The two outputs beyond the one page, over HTTP in a browser: a `--site` folder under the headers it asks for, and a
 * game with its own unbundled three.js that takes the simulation as a module. Needs the Blood compiler, a browser,
 * and three and esbuild on `NODE_PATH`.
 * @module
 */

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { type Server, createServer } from 'node:http';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { delimiter, dirname, extname, join, resolve } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { type Browser, type Page, launch } from '../../cli/browser.ts';
import { moduleFor } from '../module.ts';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const work = mkdtempSync(join(tmpdir(), 'blood-site-'));
const scene = join(work, 'scenes', 'it');
const three = (process.env['NODE_PATH'] ?? '').split(delimiter).map((base) => join(base, 'three')).find((path) => existsSync(path)) ?? '';
const TYPES: Record<string, string> = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
let browser: Browser;
let server: Server;
let origin = '';
const served: string[] = [];

/** The headers a `_headers` file gives for a path: the `/*` block, and the block of that path. */
function headers(folder: string, path: string): Record<string, string> {
    const out: Record<string, string> = {};
    const file = join(folder, '_headers');
    if (!existsSync(file)) return out;
    let applies = false;
    for (const line of readFileSync(file, 'utf8').split('\n')) {
        if (line.startsWith('/')) applies = line === '/*' || line === path;
        else if (applies && line.includes(': ')) {
            const at = line.indexOf(': ');
            out[line.slice(0, at).trim().toLowerCase()] = line.slice(at + 2);
        }
    }
    return out;
}

/** `/site/` and `/plain/` are the site, the second with no headers of its own; `/game/`, and `/three/`. */
function serve(): Server {
    return createServer((request, response) => {
        const [, top = '', ...rest] = new URL(request.url ?? '/', 'http://x').pathname.split('/');
        const path = rest.join('/') || 'index.html';
        served.push(`${top}/${path}`);
        const folder = { site: join(scene, 'site'), plain: join(scene, 'site'), game: join(work, 'game'), three }[top];
        const file = folder === undefined ? '' : resolve(folder, path);
        try {
            assert.ok(folder !== undefined && file.startsWith(folder));
            const body = top === 'game' && path === 'game.js'
                ? stripTypeScriptTypes(readFileSync(join(ROOT, 'three', 'tests', 'game', 'game.ts'), 'utf8')) : readFileSync(file);
            const type = TYPES[extname(path)] ?? 'application/octet-stream';
            const own = top === 'site' ? headers(folder, `/${path}`) : {};
            response.writeHead(200, { 'content-type': type, ...own });
            response.end(body);
        } catch {
            response.writeHead(404);
            response.end();
        }
    });
}

before(async () => {
    const tool = join(ROOT, 'moody-blood');
    execFileSync(tool, ['new', 'it', '--from', 'three'], { cwd: work });
    execFileSync(tool, ['build', 'it', '--site'], { cwd: work });
    moduleFor(join(work, 'game'));
    writeFileSync(join(work, 'game', 'index.html'), readFileSync(join(ROOT, 'three', 'tests', 'game', 'index.html')));
    server = serve();
    await new Promise<void>((done) => { server.listen(0, '127.0.0.1', done); });
    const address = server.address();
    assert.ok(typeof address === 'object' && address !== null);
    origin = `http://127.0.0.1:${address.port}`;
    browser = await launch();
});

after(async () => {
    await browser.close();
    server.close();
    execFileSync('chmod', ['-R', 'u+w', work]);
    rmSync(work, { recursive: true, force: true });
});

/** Opens a page and collects what goes wrong in it. */
async function open(path: string, use: (page: Page, problems: string[]) => Promise<void>): Promise<void> {
    const context = await browser.newContext({ viewport: { width: 640, height: 360 } });
    try {
        const page = await context.newPage();
        const problems: string[] = [];
        page.on('console', (message) => { if (message.type() === 'error') problems.push(message.text()); });
        page.on('pageerror', (error) => { problems.push(error.message); });
        await page.addInitScript('window.__moodyFreeze = true');
        await page.goto(`${origin}${path}`);
        await use(page, problems);
    } finally {
        await context.close();
    }
}

for (const [name, path] of [['under its own headers', '/site/'], ['from a host that does not name wasm', '/plain/']] as const) {
    test(`a site build runs ${name}`, async () => {
        await open(path, async (page, problems) => {
            const frame = page.frames()[0];
            assert.ok(frame !== undefined);
            await frame.waitForFunction(() => window.__moody !== undefined && window.__moody.frames > 0, undefined, { timeout: 60000 });
            assert.deepEqual(problems, []);
        });
    });
}

test('a site build is hashed files beside its page', () => {
    const files = readdirSync(join(scene, 'site')).sort();
    assert.match(files.join(' '), /^_headers app-[0-9a-f]{10}\.js index\.html sim-[0-9a-f]{10}\.wasm$/);
});

test('the module has no imports', async () => {
    const module = await WebAssembly.compile(readFileSync(join(work, 'game', 'blood-sim.wasm')));
    assert.deepEqual(WebAssembly.Module.imports(module), []);
});

test('a game with its own three.js takes the simulation with no build step', async () => {
    for (const file of ['blood-sim.js', 'blood-three.js']) {
        assert.doesNotMatch(readFileSync(join(work, 'game', file), 'utf8'), /^\s*import[\s{*]/m, `${file} imports`);
    }
    served.length = 0;
    await open('/game/index.html', async (page, problems) => {
        const frame = page.frames()[0];
        assert.ok(frame !== undefined);
        await frame.waitForFunction(() => (window.game?.frames ?? 0) >= 90, undefined, { timeout: 90000 });
        const game = await frame.evaluate(() => window.game);
        assert.equal(game?.count, 80);
        assert.ok((game?.moved ?? 0) > 0.5, 'the balls fell');
        assert.deepEqual(problems.filter((problem) => !problem.includes('404')), []);
        await page.screenshot({ path: process.env['SHOT'] ?? join(work, 'game.png') });
    });
    assert.equal(served.filter((path) => path.endsWith('three.module.js')).length, 1);
});
