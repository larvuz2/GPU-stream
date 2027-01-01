/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Builds the sound map kit (`src/soundmap/`) into files any web page can use by themselves.
 *
 * ```bash
 * node --experimental-strip-types scripts/soundmap.ts             # into dist-soundmap/
 * node --experimental-strip-types scripts/soundmap.ts ../out      # into a folder of your choice
 * node --experimental-strip-types scripts/soundmap.ts --fixtures  # rewrites the analyzer's expected numbers
 * ```
 *
 * It writes `soundmap.js`, a classic script that puts `SoundMap` on the window; `soundmap-maps.js`,
 * which adds the looks, the shader snippets, and the functions of the 78 mappings to it; both again
 * as ES modules (`.mjs`); and `mappings.json` and `presets.json`, the sound and picture mappings and
 * the ready-made looks, minified. None of them is kept in the repository. The bundler is the one Vite
 * builds the site with. Each script has a size it may not pass, since a page inlines it: one over that
 * fails the build.
 * @module
 */
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';
import { build } from 'rolldown';

/** The kit's sources. */
const KIT = path.resolve(import.meta.dirname, '../src/soundmap');

/** The scripts a page loads, each with its source, its format, and the most bytes it may have. */
const SCRIPTS = [
  { file: 'soundmap.js', entry: 'global.ts', format: 'iife', most: 50_000 },
  { file: 'soundmap.mjs', entry: 'index.ts', format: 'esm', most: 50_000 },
  { file: 'soundmap-maps.js', entry: 'maps/global.ts', format: 'iife', most: 60_000 },
  { file: 'soundmap-maps.mjs', entry: 'maps/index.ts', format: 'esm', most: 60_000 },
] as const;

/** What an agent or the machine's command reads beside them. */
const DATA = ['mappings.json', 'presets.json'];

/**
 * Bundles one entry into one file.
 *
 * @param entry The source, relative to the kit.
 * @param file Where the bundle goes.
 * @param format A classic script or an ES module.
 * @param minify Whether it is for a page to download.
 */
async function bundle(entry: string, file: string, format: 'iife' | 'esm', minify: boolean): Promise<void> {
  await build({
    input: path.join(KIT, entry),
    transform: { target: 'es2022' },
    logLevel: 'warn',
    output: { file, format, minify, codeSplitting: false, comments: false },
  });
}

/**
 * Whether a module is the bundle of `fixtures/expected.ts`.
 *
 * @param value The module.
 * @returns Whether it exports what reads the numbers.
 */
function isReader(value: unknown): value is { expectedOfAll: () => unknown } {
  return typeof value === 'object' && value !== null && 'expectedOfAll' in value && typeof value.expectedOfAll === 'function';
}

/** Writes the numbers the analyzers are held to, as the sources read them now. */
async function writeFixtures(): Promise<void> {
  const folder = await mkdtemp(path.join(tmpdir(), 'soundmap-'));
  try {
    const file = path.join(folder, 'expected.mjs');
    await bundle('fixtures/expected.ts', file, 'esm', false);
    const made: unknown = await import(pathToFileURL(file).href);
    if (!isReader(made)) {
      throw new Error('fixtures/expected.ts exports no expectedOfAll.');
    }
    const numbers = made.expectedOfAll();
    await writeFile(path.join(KIT, 'fixtures/expected.json'), `${JSON.stringify(numbers)}\n`);
  } finally {
    await rm(folder, { recursive: true, force: true });
  }
}

/**
 * Writes the kit's files and prints their sizes.
 *
 * @param into The folder.
 * @throws {Error} Where a script is over its limit.
 */
async function writeKit(into: string): Promise<void> {
  await mkdir(into, { recursive: true });
  for (const name of DATA) {
    const data: unknown = JSON.parse(await readFile(path.join(KIT, name), 'utf8'));
    await writeFile(path.join(into, name), JSON.stringify(data));
  }
  const sizes: Record<string, { bytes: number; gzip: number }> = {};
  const weigh = async (name: string): Promise<number> => {
    const bytes = await readFile(path.join(into, name));
    sizes[name] = { bytes: bytes.length, gzip: gzipSync(bytes).length };
    return bytes.length;
  };
  for (const { file, entry, format, most } of SCRIPTS) {
    await bundle(entry, path.join(into, file), format, true);
    const bytes = await weigh(file);
    if (bytes > most) {
      throw new Error(`${file} is ${String(bytes)} bytes, over ${String(most)}.`);
    }
  }
  for (const name of DATA) {
    await weigh(name);
  }
  console.log(JSON.stringify({ folder: into, files: sizes }, null, 2));
}

const asked = process.argv[2];
if (asked === '--fixtures') {
  await writeFixtures();
} else {
  await writeKit(path.resolve(asked ?? path.join(import.meta.dirname, '../dist-soundmap')));
}
