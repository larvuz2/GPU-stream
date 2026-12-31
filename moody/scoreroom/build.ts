/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Builds the Score Room's program and writes it as the archive the site's build unpacks.
 *
 * The pinned revision of the open-source project (`upstream.json`) is taken as git has it, from a
 * checkout given by argument or a fresh clone, into a work folder of its own, so nothing local to
 * the checkout reaches the build. The patches (`patches/`) are applied there, the overlay
 * (`overlay/`) and the page's contract are copied in beside them, the overlay is type-checked
 * against both, and Vite builds it. A notices page is written from what was bundled, and the
 * result is zipped with sorted names and one fixed time, so the same input gives the same bytes and
 * the catalog can pin the archive by its SHA-256.
 *
 * ```bash
 * node --experimental-strip-types build.ts [checkout] [--work folder] [--pin]
 * ```
 *
 * `checkout` is a clone of the project that has the pinned commit; its `node_modules` are used
 * where its lock file is the pinned one, else the work folder installs its own. `--work` keeps the
 * work folder (by default one under the system's temporary folder, removed after). `--pin` writes
 * the archive's SHA-256 into the catalog.
 * @module
 */
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { crc32, deflateRawSync } from 'node:zlib';

import { noticesPage } from './notices.ts';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MOODY = path.resolve(HERE, '..');
const CATALOG = path.join(MOODY, 'catalog.json');
const ARCHIVES = path.join(MOODY, 'web', 'engines', 'archives');
const CONTRACT = path.join(MOODY, 'web', 'src', 'engines', 'scoreroom', 'contract.ts');

/** The catalog app the archive is for. */
const APP = 'scoreroom';

/** The most the archive may be, in bytes. */
const ARCHIVE_LIMIT = 15 * 1024 * 1024;

/** The one time every file in the archive is given: 1980-01-01 00:00, the first a zip can say. */
const DOS_DATE = (0 << 9) | (1 << 5) | 1;

/** What the pin file says. */
interface Upstream {
  repository: string;
  commit: string;
}

/**
 * The pin file, checked.
 *
 * @throws Error for one that does not say the repository and the commit.
 */
function upstreamOf(text: string): Upstream {
  const value: unknown = JSON.parse(text);
  if (
    typeof value === 'object' &&
    value !== null &&
    'repository' in value &&
    typeof value.repository === 'string' &&
    'commit' in value &&
    typeof value.commit === 'string'
  ) {
    return { repository: value.repository, commit: value.commit };
  }
  throw new Error('upstream.json does not say the repository and the commit');
}

/** Runs a program in a folder, its output shown. */
function run(command: string, args: readonly string[], cwd: string, env: Record<string, string> = {}): void {
  execFileSync(command, args, { cwd, stdio: 'inherit', env: { ...process.env, ...env } });
}

/** The files of a folder and its folders, as paths from it, in one order everywhere. */
function filesUnder(folder: string): string[] {
  return readdirSync(folder, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => path.relative(folder, path.join(entry.parentPath, entry.name)).split(path.sep).join('/'))
    .sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
}

/** A zip of `files` under `app/`, byte for byte the same for the same files. */
function zipOf(folder: string): Buffer {
  const parts: Buffer[] = [];
  const directory: Buffer[] = [];
  let offset = 0;
  for (const file of filesUnder(folder)) {
    const name = Buffer.from(`app/${file}`);
    const bytes = readFileSync(path.join(folder, file));
    const deflated = deflateRawSync(bytes, { level: 9 });
    const stored = deflated.length >= bytes.length;
    const data = stored ? bytes : deflated;
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(stored ? 0 : 8, 8);
    local.writeUInt16LE(DOS_DATE, 12);
    local.writeUInt32LE(crc32(bytes), 14);
    local.writeUInt32LE(data.length, 18);
    local.writeUInt32LE(bytes.length, 22);
    local.writeUInt16LE(name.length, 26);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50, 0);
    entry.writeUInt16LE(20, 4);
    local.copy(entry, 6, 4, 30);
    entry.writeUInt32LE(offset, 42);
    parts.push(local, name, data);
    directory.push(entry, name);
    offset += local.length + name.length + data.length;
  }
  const central = Buffer.concat(directory);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(directory.length / 2, 8);
  end.writeUInt16LE(directory.length / 2, 10);
  end.writeUInt32LE(central.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, central, end]);
}

/** Puts the pinned tree of the project in `source`. */
function takeSource(upstream: Upstream, checkout: string | undefined, work: string, source: string): void {
  let from = checkout;
  if (from === undefined) {
    from = path.join(work, 'clone');
    run('git', ['clone', '--filter=blob:none', '--no-checkout', upstream.repository, from], work);
  }
  const tree = path.join(work, 'tree.tar');
  run('git', ['-C', from, 'archive', '--output', tree, upstream.commit], work);
  mkdirSync(source, { recursive: true });
  run('tar', ['-xf', tree, '-C', source], work);
  rmSync(tree);
  const modules = path.join(from, 'node_modules');
  const lock = (folder: string): string => readFileSync(path.join(folder, 'package-lock.json'), 'utf8');
  if (existsSync(modules) && lock(from) === lock(source)) {
    // A copy and never a link: the bundler orders its chunks by where each module really is.
    cpSync(modules, path.join(source, 'node_modules'), { recursive: true, verbatimSymlinks: true });
  } else {
    run('npm', ['ci', '--no-audit', '--no-fund'], source);
  }
}

/** The archive for the source in `source`. */
function build(source: string, version: string, upstream: Upstream): Buffer {
  const patches = path.join(HERE, 'patches');
  for (const patch of readdirSync(patches).sort()) {
    // The ceiling keeps git from taking a repository around the work folder for the tree's own.
    run('git', ['apply', '--whitespace=error', path.join(patches, patch)], source, {
      GIT_CEILING_DIRECTORIES: path.dirname(source),
    });
  }
  const overlay = path.join(source, 'moody');
  cpSync(path.join(HERE, 'overlay'), overlay, { recursive: true });
  cpSync(CONTRACT, path.join(overlay, 'contract.ts'));
  // The overlay is checked with the app it is built into, as the upstream checks its own static build.
  const config = (options: Record<string, unknown>, include: string[]): string =>
    JSON.stringify({ extends: '../tsconfig.app.json', compilerOptions: { composite: false, ...options }, include, exclude: ['../**/*.test.ts', '../**/*.test.tsx'] });
  writeFileSync(path.join(overlay, 'tsconfig.json'), config({}, ['./*.ts', './*.tsx', '../app/frontend', '../standalone/*.d.ts', './vite.config.ts']));
  const bin = (name: string): string => path.join(source, 'node_modules', '.bin', name);
  run(bin('tsc'), ['-p', 'moody/tsconfig.json'], source);
  const bundled = path.join(source, 'moody', 'bundled.json');
  run(bin('vite'), ['build', '-c', 'moody/vite.config.ts'], source, {
    SCORE_ROOM_VERSION: version,
    SCORE_ROOM_BUNDLED: bundled,
  });
  const dist = path.join(overlay, 'dist');
  writeFileSync(path.join(dist, 'LICENSES.html'), noticesPage(source, bundled, upstream));
  return zipOf(dist);
}

/** The catalog's text and the entry of the app's browser build in it. */
function catalogEntry(): { text: string; found: string; version: string; pinned: string } {
  const text = readFileSync(CATALOG, 'utf8');
  const entry = /"id": "scoreroom",[\s\S]*?"browser": \{\s*"version": "([^"]+)",\s*"sha256": "([0-9a-f]{64})"/.exec(text);
  const [found, version, pinned] = entry ?? [];
  if (found === undefined || version === undefined || pinned === undefined) {
    throw new Error(`${CATALOG} has no browser build for ${APP}`);
  }
  return { text, found, version, pinned };
}

/** Builds, writes the archive, and says what it is. */
function main(): void {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: { work: { type: 'string' }, pin: { type: 'boolean', default: false } },
  });
  const upstream = upstreamOf(readFileSync(path.join(HERE, 'upstream.json'), 'utf8'));
  const { version } = catalogEntry();
  const work = values.work === undefined ? mkdtempSync(path.join(tmpdir(), 'scoreroom-')) : path.resolve(values.work);
  mkdirSync(work, { recursive: true });
  const source = path.join(work, 'source');
  rmSync(source, { recursive: true, force: true });
  try {
    takeSource(upstream, positionals[0] === undefined ? undefined : path.resolve(positionals[0]), work, source);
    const archive = build(source, version, upstream);
    if (archive.length > ARCHIVE_LIMIT) {
      throw new Error(`the archive is ${archive.length} bytes, over the ${ARCHIVE_LIMIT} it may be`);
    }
    mkdirSync(ARCHIVES, { recursive: true });
    const name = `${APP}-web-${version}.zip`;
    writeFileSync(path.join(ARCHIVES, name), archive);
    const sha256 = createHash('sha256').update(archive).digest('hex');
    console.log(`${name}: ${archive.length} bytes, SHA-256 ${sha256}`);
    // Read again: the build takes a while, and the catalog may have been edited meanwhile.
    const catalog = catalogEntry();
    if (values.pin) {
      writeFileSync(CATALOG, catalog.text.replace(catalog.found, (entry) => entry.replace(catalog.pinned, sha256)));
    } else if (sha256 !== catalog.pinned) {
      console.log(`The catalog pins ${catalog.pinned}: run with --pin to pin this build.`);
    }
  } finally {
    if (values.work === undefined) {
      rmSync(work, { recursive: true, force: true });
    }
  }
}

main();
