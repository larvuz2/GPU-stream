/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * `node three/module.ts OUT`: the Blood simulation for a game that has its own three.js and render loop, with no
 * build step of the game's. Writes three files into `OUT`:
 *
 * - `blood-sim.js`, a plain ES module that imports nothing (`parts/bridge.ts`, types stripped);
 * - `blood-three.js`, the instancing that draws a system with the three.js it is handed (`parts/adapter.ts`);
 * - `blood-sim.wasm`, the module, with no imports.
 * @module
 */

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { compile } from '../cli/compiler.ts';
import { prepare } from '../cli/three.ts';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');

/**
 * Writes the three files.
 * @param out The folder, made where absent.
 */
export function moduleFor(out: string): void {
    const work = mkdtempSync(join(tmpdir(), 'blood-module-'));
    try {
        prepare(ROOT, work);
        execFileSync('chmod', ['-R', 'u+w', work]);
        compile(work);
        mkdirSync(out, { recursive: true });
        copyFileSync(join(work, 'dist', 'scene.wasm'), join(out, 'blood-sim.wasm'));
        for (const [from, to] of [['bridge', 'blood-sim'], ['adapter', 'blood-three']] as const) {
            const source = stripTypeScriptTypes(readFileSync(join(ROOT, 'three', 'parts', `${from}.ts`), 'utf8'));
            writeFileSync(join(out, `${to}.js`), source);
        }
    } finally {
        rmSync(work, { recursive: true, force: true });
    }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
    const out = process.argv[2];
    if (out === undefined) {
        console.error('usage: node three/module.ts OUT');
        process.exitCode = 1;
    } else {
        moduleFor(resolve(out));
        console.log(`wrote blood-sim.js, blood-three.js, and blood-sim.wasm to ${resolve(out)}`);
    }
}
