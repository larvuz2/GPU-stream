/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Makes each experiment one file that asks the network for nothing, and keeps the bench the pages share the same.
 *
 * ```bash
 * node pack.ts out/ terrain.html type.html   # those pages, packed into out/; every page where none is named
 * node pack.ts --bench                       # writes bench.html into every page that has its place
 * ```
 *
 * A packed page holds the kit in place of `<script src="soundmap.js">`, and in place of each address of
 * `cdn.jsdelivr.net/npm/` the file of that package as it is installed: a font as a `data:` address, and the module an
 * import map names bundled with the page's own module, with only what the page uses of it. The kit's scripts are read
 * from `MOODY_SOUND_WEB`, or from `moody/web/dist-soundmap`, where `moody/web/scripts/soundmap.ts` builds them. The
 * packages and the bundler (Rolldown, else esbuild) are those of `moody/web`, or those on `NODE_PATH`.
 * @module
 */
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';

/** What is used of esbuild, which the site does not install. */
interface Esbuild {
  /** Bundles, and answers the files in place of writing them. */
  readonly build: (options: Readonly<Record<string, unknown>>) => Promise<{ readonly outputFiles: readonly { readonly text: string }[] }>;
}

/** This folder. */
const HERE = import.meta.dirname;
/** The site's folder in a checkout. */
const WEB = path.resolve(HERE, '../../../web');
/** Finds the site's packages, and then those on `NODE_PATH`. */
const load = createRequire(path.join(WEB, 'package.json'));
/** The bench's place in a page. */
const BENCH = /<!-- bench[^]*?<!-- \/bench -->\n/;
/** An address of a package's file. */
const ADDRESS = /https:\/\/cdn\.jsdelivr\.net\/npm\/((?:@[^/@]+\/)?[^/@]+)@[^/]+\/([^"')\s]+)/g;

/** The pages, by their file's name. */
function pages(): string[] {
  return readdirSync(HERE).filter((name) => name.endsWith('.html') && name !== 'bench.html');
}

/** Writes the bench into every page that has a place for it. */
function writeBench(): void {
  const bench = readFileSync(path.join(HERE, 'bench.html'), 'utf8');
  for (const name of pages()) {
    const file = path.join(HERE, name);
    const page = readFileSync(file, 'utf8');
    if (BENCH.test(page)) {
      writeFileSync(file, page.replace(BENCH, () => bench));
    }
  }
}

/**
 * Makes text safe inside a script element.
 *
 * @param text The script.
 * @returns It, with no end of a script in it.
 */
function inScript(text: string): string {
  return text.trim().replaceAll(/<\/(?=script)/gi, '<\\/');
}

/**
 * Bundles a module with the packages it imports.
 *
 * @param text The module.
 * @returns A classic script.
 */
async function bundled(text: string): Promise<string> {
  const entry = path.join(WEB, '.experiment-entry.mjs');
  const file = path.join(tmpdir(), `experiment-${String(process.pid)}.js`);
  try {
    const { build }: typeof import('rolldown') = load('rolldown');
    const virtual = { name: 'page', resolveId: (id: string) => (id === entry ? id : null), load: (id: string) => (id === entry ? text : null) };
    const made = await build({ input: entry, write: false, plugins: [virtual], output: { file, format: 'iife', minify: true, comments: false } });
    return made.output[0].code;
  } catch (problem) {
    if (!(problem instanceof Error && 'code' in problem && problem.code === 'MODULE_NOT_FOUND')) {
      throw problem;
    }
    const { build }: Esbuild = load('esbuild');
    const made = await build({ stdin: { contents: text, resolveDir: HERE }, bundle: true, minify: true, format: 'iife', write: false, nodePaths: (process.env.NODE_PATH ?? '').split(path.delimiter) });
    return made.outputFiles[0]?.text ?? '';
  }
}

/**
 * Packs one page.
 *
 * @param name Its file's name.
 * @returns The page.
 */
async function packed(name: string): Promise<string> {
  const kit = process.env.MOODY_SOUND_WEB ?? path.join(WEB, 'dist-soundmap');
  let page = readFileSync(path.join(HERE, name), 'utf8');
  page = page.replaceAll(/<script src="(soundmap[a-z-]*\.js)"><\/script>/g, (_, file: string) => `<script>${inScript(readFileSync(path.join(kit, file), 'utf8'))}</script>`);
  const module = /<script type="module">([^]*?)<\/script>/.exec(page)?.[1];
  if (page.includes('type="importmap"') && module !== undefined) {
    const script = inScript(await bundled(module));
    page = page.replace(/<script type="importmap">[^]*?<\/script>\n/, '').replace(/<script type="module">[^]*?<\/script>/, () => `<script>${script}</script>`);
  }
  return page.replaceAll(ADDRESS, (_, id: string, file: string) => `data:font/woff2;base64,${readFileSync(path.join(path.dirname(load.resolve(`${id}/package.json`)), file)).toString('base64')}`);
}

const [first, ...named] = process.argv.slice(2);
if (first === '--bench') {
  writeBench();
} else if (first === undefined) {
  throw new Error('Say the folder the packed pages go to, or --bench.');
} else {
  mkdirSync(first, { recursive: true });
  for (const name of named.length > 0 ? named : pages()) {
    const page = await packed(name);
    writeFileSync(path.join(first, name), page);
    console.log(`${name}  ${String(Math.round(Buffer.byteLength(page) / 1000))} kB`);
  }
}
