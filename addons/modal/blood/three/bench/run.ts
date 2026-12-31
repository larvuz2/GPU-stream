/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * `node three/bench/run.ts [node|chromium]`: the table of `bench.ts` in Node and in the browser, each count three
 * times (the largest crowds with neighbors once), the median kept. Needs the Blood compiler, esbuild on `NODE_PATH`, and a browser.
 * @module
 */

import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { loadavg, tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { launch } from '../../cli/browser.ts';
import { moduleFor } from '../module.ts';
import { exported } from '../parts/bridge.ts';
import { type Result, measure } from './bench.ts';

declare global {
    interface Window {
        bench?: (wasm: number[], count: number, neighbors: boolean) => Promise<Result>;
    }
}

const HERE = dirname(fileURLToPath(import.meta.url));
const ALONE = [10_000, 50_000, 100_000, 250_000];
const NEIGHBORS = [2_500, 10_000, 50_000, 100_000, 250_000];

/** The counts of one kind, each with how often it runs: the largest crowds once. */
function plan(neighbors: boolean): [number, number][] {
    return (neighbors ? NEIGHBORS : ALONE).map((count) => [count, neighbors && count >= 100_000 ? 1 : 3]);
}

function middle(results: Result[]): Result {
    const pick = (key: 'blood' | 'script'): number => results.map((r) => r[key]).sort((a, b) => a - b)[results.length >> 1] ?? 0;
    const first = results[0];
    if (first === undefined) throw new Error('nothing ran');
    return { ...first, blood: pick('blood'), script: pick('script') };
}

function row(where: string, r: Result): string {
    return `| ${where} | ${r.count / 1000}k | ${r.neighbors ? 'yes' : 'no'} | ${r.blood.toFixed(2)} | ${r.script.toFixed(2)} | ${(r.script / r.blood).toFixed(2)} | ${r.drift.toExponential(1)} |`;
}

const work = mkdtempSync(join(tmpdir(), 'blood-bench-'));
try {
    moduleFor(work);
    const bytes = readFileSync(join(work, 'blood-sim.wasm'));
    console.log(`load ${loadavg()[0]?.toFixed(2)}, node ${process.version}`);
    console.log('| where | particles | neighbors | Blood ms | TypeScript ms | TS / Blood | drift |\n|---|---|---|---|---|---|---|');
    const only = process.argv[2];
    for (const neighbors of only === 'chromium' ? [] : [false, true]) {
        for (const [count, times] of plan(neighbors)) {
            const runs: Result[] = [];
            for (let i = 0; i < times; i++) {
                const { instance } = await WebAssembly.instantiate(bytes, {});
                runs.push(measure(exported(instance), count, neighbors));
            }
            console.log(row('Node', middle(runs)));
        }
    }
    const page = join(work, 'page.js');
    execFileSync(process.execPath, ['-e', `require('esbuild').buildSync({ stdin: { contents: ${JSON.stringify(
        "import { measure } from './bench.ts'; import { exported } from '../parts/bridge.ts';"
        + 'window.bench = async (bytes, count, neighbors) => measure(exported((await WebAssembly.instantiate(new Uint8Array(bytes), {})).instance), count, neighbors);',
    )}, resolveDir: ${JSON.stringify(resolve(HERE))}, loader: 'ts' }, bundle: true, format: 'iife', outfile: ${JSON.stringify(page)} })`]);
    const browser = await launch();
    try {
        const context = await browser.newContext({ viewport: { width: 320, height: 200 } });
        const tab = await context.newPage();
        await tab.route('https://bench.test/', async (route) => {
            await route.fulfill({ contentType: 'text/html', body: `<!doctype html><script>${readFileSync(page, 'utf8').replace(/<\/script/g, '<\\/script')}</script>` });
        });
        await tab.goto('https://bench.test/');
        const frame = tab.frames()[0];
        if (frame === undefined) throw new Error('no page');
        for (const neighbors of only === 'node' ? [] : [false, true]) {
            for (const [count, times] of plan(neighbors)) {
                const runs: Result[] = [];
                for (let i = 0; i < times; i++) {
                    const run = await frame.evaluate(async ({ b, c, n }) => window.bench?.(b, c, n), { b: [...bytes], c: count, n: neighbors });
                    if (run !== undefined) runs.push(run);
                }
                console.log(row('Chromium', middle(runs)));
            }
        }
    } finally {
        await browser.close();
    }
    console.log(`load ${loadavg()[0]?.toFixed(2)}`);
} finally {
    execFileSync('chmod', ['-R', 'u+w', work]);
    rmSync(work, { recursive: true, force: true });
}
