/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Builds the studio's own game program (`web/src/games/sandbox/main.ts`) as the one classic script
 * the game frame runs: `node build.ts <out folder>` writes `program.js` there.
 * @module
 */
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const web = fileURLToPath(new URL('../../../../../web/', import.meta.url));
const vite = (await import(pathToFileURL(createRequire(`${web}package.json`).resolve('vite')).href)) as typeof import('vite');
const [out] = process.argv.slice(2);
if (out === undefined) {
  throw new Error('usage: node build.ts <out folder>');
}
await vite.build({
  root: web,
  configFile: false,
  logLevel: 'error',
  publicDir: false,
  build: {
    outDir: out,
    emptyOutDir: false,
    lib: { entry: `${web}src/games/sandbox/main.ts`, formats: ['iife'], name: 'game', fileName: () => 'program.js' },
  },
});
