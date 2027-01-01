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
 * It writes `soundmap.js`, a classic script that puts `SoundMap` on the window; `soundmap.mjs`, the
 * same as an ES module; and `mappings.json`, the sound and picture mappings, minified. None of them
 * is kept in the repository. The bundler is the one Vite builds the site with, and the two scripts
 * are held under 40 KB each: one over that fails the build, since a page inlines them.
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

/** The most bytes either script may have. */
const MOST_BYTES = 40_000;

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
    output: { file, format, minify, codeSplitting: false },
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
  await bundle('global.ts', path.join(into, 'soundmap.js'), 'iife', true);
  await bundle('index.ts', path.join(into, 'soundmap.mjs'), 'esm', true);
  const mappings: unknown = JSON.parse(await readFile(path.join(KIT, 'mappings.json'), 'utf8'));
  await writeFile(path.join(into, 'mappings.json'), JSON.stringify(mappings));
  const sizes: Record<string, { bytes: number; gzip: number }> = {};
  for (const name of ['soundmap.js', 'soundmap.mjs', 'mappings.json']) {
    const bytes = await readFile(path.join(into, name));
    sizes[name] = { bytes: bytes.length, gzip: gzipSync(bytes).length };
    if (name !== 'mappings.json' && bytes.length > MOST_BYTES) {
      throw new Error(`${name} is ${String(bytes.length)} bytes, over ${String(MOST_BYTES)}.`);
    }
  }
  console.log(JSON.stringify({ folder: into, files: sizes }, null, 2));
}

const asked = process.argv[2];
if (asked === '--fixtures') {
  await writeFixtures();
} else {
  await writeKit(path.resolve(asked ?? path.join(import.meta.dirname, '../dist-soundmap')));
}
