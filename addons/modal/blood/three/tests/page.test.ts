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
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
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

/** A 4 by 4 red picture. */
const PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAEElEQVR4nGP4z8AARwzEcQCukw/x0F+kvAAAAABJRU5ErkJggg==';

/** A binary glTF of one textured quad that slides along x over a second. */
function card(): Buffer {
    const floats = (values: number[]): Buffer => Buffer.from(new Float32Array(values).buffer);
    const views = [
        floats([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), floats([0, 1, 1, 1, 1, 0, 0, 0]),
        Buffer.from(new Uint16Array([0, 1, 2, 0, 2, 3]).buffer), floats([0, 1]), floats([0, 0, 0, 1, 0, 0]),
        Buffer.from(PNG, 'base64'),
    ];
    let offset = 0;
    const padded = views.map((view) => Buffer.concat([view, Buffer.alloc((4 - view.length % 4) % 4)]));
    const bufferViews = views.map((view, i) => {
        const made = { buffer: 0, byteOffset: offset, byteLength: view.length };
        offset += padded[i]?.length ?? 0;
        return made;
    });
    const gltf = {
        asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }],
        meshes: [{ primitives: [{ attributes: { POSITION: 0, TEXCOORD_0: 1 }, indices: 2, material: 0 }] }],
        materials: [{ pbrMetallicRoughness: { baseColorTexture: { index: 0 }, metallicFactor: 0 } }],
        textures: [{ source: 0 }], images: [{ bufferView: 5, mimeType: 'image/png' }],
        accessors: [
            { bufferView: 0, componentType: 5126, count: 4, type: 'VEC3', min: [-0.5, -0.5, 0], max: [0.5, 0.5, 0] },
            { bufferView: 1, componentType: 5126, count: 4, type: 'VEC2' },
            { bufferView: 2, componentType: 5123, count: 6, type: 'SCALAR' },
            { bufferView: 3, componentType: 5126, count: 2, type: 'SCALAR', min: [0], max: [1] },
            { bufferView: 4, componentType: 5126, count: 2, type: 'VEC3' },
        ],
        animations: [{ name: 'slide', samplers: [{ input: 3, output: 4 }], channels: [{ sampler: 0, target: { node: 0, path: 'translation' } }] }],
        bufferViews, buffers: [{ byteLength: offset }],
    };
    const text = Buffer.from(JSON.stringify(gltf));
    const json = Buffer.concat([text, Buffer.alloc((4 - text.length % 4) % 4, 0x20)]);
    const head = (values: number[]): Buffer => Buffer.from(new Uint32Array(values).buffer);
    const bin = Buffer.concat(padded);
    return Buffer.concat([
        head([0x46546c67, 2, 28 + json.length + bin.length, json.length, 0x4e4f534a]), json, head([bin.length, 0x004e4942]), bin,
    ]);
}

test('a textured, animated model loads from the page under the policy', async () => {
    const tool = join(ROOT, 'moody-blood');
    execFileSync(tool, ['new', 'model', '--from', 'three'], { cwd: work });
    const scene = join(work, 'scenes', 'model');
    cpSync(join(ROOT, 'three', 'tests', 'model', 'scene.ts'), join(scene, 'scene.ts'));
    mkdirSync(join(scene, 'assets'));
    writeFileSync(join(scene, 'assets', 'card.glb'), card());
    execFileSync(tool, ['build', 'model'], { cwd: work });
    const context = await browser.newContext({ viewport: { width: 320, height: 240 } });
    try {
        const problems: string[] = [];
        const frame = await show(await context.newPage(), readFileSync(join(scene, 'dist', 'index.html'), 'utf8'), problems, { live: true });
        await frame.waitForFunction(() => (window.__model?.x ?? 0) > 0.1 && (window.__model?.width ?? 0) === 4, undefined, { timeout: 90000 });
        assert.deepEqual(await frame.evaluate(() => window.__model?.clips), ['slide']);
        assert.deepEqual(problems, []);
    } finally {
        await context.close();
    }
});

test('walking moves the camera, and the night parts raise nothing', async () => {
    const tool = join(ROOT, 'moody-blood');
    for (const name of ['walk', 'night']) {
        execFileSync(tool, ['new', name, '--from', 'three'], { cwd: work });
        const scene = join(work, 'scenes', name);
        cpSync(join(ROOT, 'three', 'tests', 'parts', `${name}.ts`), join(scene, 'scene.ts'));
        execFileSync(tool, ['build', name], { cwd: work });
        const context = await browser.newContext({ viewport: { width: 320, height: 240 } });
        try {
            const problems: string[] = [];
            const page = await context.newPage();
            const frame = await show(page, readFileSync(join(scene, 'dist', 'index.html'), 'utf8'), problems, { live: true });
            await frame.waitForFunction(() => (window.__moody?.frames ?? 0) >= 3, undefined, { timeout: 90000 });
            if (name === 'walk') {
                await frame.evaluate(() => { window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW' })); });
                await frame.waitForFunction(() => (window.__walk?.z ?? 0) < 0.2, undefined, { timeout: 90000 });
            } else {
                await frame.evaluate(() => {
                    for (let i = 0; i < 4; i += 1) window.dispatchEvent(new KeyboardEvent('keydown', { code: 'ArrowDown' }));
                });
                await frame.waitForFunction(() => (window.__route ?? 0) > 0.2, undefined, { timeout: 90000 });
            }
            assert.deepEqual(problems, []);
        } finally {
            await context.close();
        }
    }
});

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
