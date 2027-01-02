/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Fetches the builds of the apps that run in the browser, before the site is built or served.
 *
 * An app whose catalog entry has `browser` has a build of itself for the browser, of one of two
 * kinds. The Craft apps ship theirs with each
 * release: `<id>-web-<version>.zip` among the release's files at its `source`, a static folder
 * with the program as WebAssembly, the script that loads it, and whatever the program fetches as
 * it runs (fonts, icons, a worker). The site serves that folder from its own origin
 * (`/engines/<id>/`), which is what lets the studio page frame the app, hand it the project's
 * files, and call its commands (`src/studio/browserEngine.ts`). The build is far too large to
 * keep in the repository and is not the site's own work, so it is taken here, by the version and
 * the hash the catalog pins, into `public/engines/<id>/`, which Vite copies into the site as it
 * is.
 *
 * The archive is believed only by its SHA-256, the one the release's own `SHA256SUMS.txt` lists,
 * so a build of the site carries exactly the program the catalog names or fails. Of the archive,
 * the files of its one folder are taken, each by a path of plain names, so none can land outside
 * the app's folder, and nested folders keep their place. Its page is left out, since the site's
 * own stands in its place (`engines/<id>/index.html`, a page with no inline script, which the
 * site's content policy requires), and so are the sample server rules, the notes for people
 * hosting it, and the compressed copies some releases ship beside each file (the host compresses
 * what it serves). The licenses and the notices it ships are kept beside the program, as its
 * licenses ask.
 *
 * The apps do not start the same way, and their files are not all named alike (a Trunk build
 * names its loader and program after a hash of the build). So before its page is left out, the
 * release's page is read for how it starts the program ({@link bootOf}): which files are the
 * loader and the program, whether the page compiles the program itself, what starts it and with
 * what, and what the page publishes on the window. Those facts are kept in the build's mark
 * (`build.json`'s `boot`, `src/lib/engineBoot.ts`), which the site's page reads to do the same
 * (`src/engines/host.ts`). A page this cannot read, or one that names a file the archive does not
 * hold, fails the build here rather than serving an app that cannot start; so does a site page
 * without the canvas the program draws on.
 *
 * The other kind is a site of its own, everything under `app/`, which the site's page frames: the
 * Score Room's, which the repository builds (`moody/scoreroom`) and carries in `engines/archives/`.
 * It has no loader and no canvas, so there is no page to read and its mark says `framed` in place
 * of `boot`. Every file of it must be under `app/` by a path of plain names, since it is built here
 * to that shape.
 *
 * An app may have a bank as well (`bank` in its entry): recordings its page loads one at a time. The
 * archive, `<id>-bank-<version>.zip`, holds them by plain names and nothing else, is checked by its
 * hash in the same way, and is unpacked into `public/engines/<id>-bank/` with a mark that says `bank`.
 *
 * An archive the repository carries in `engines/archives/` is taken before any other, checked by
 * the same hash. A folder already holding the pinned build is left alone, so only the first build
 * and a build after the pin moved download anything. Where there is no network,
 * `MOODY_ENGINES_DIR` names a folder that holds the releases' archives.
 *
 * Run by `npm run build` and `npm run dev`; `npm run engines` runs it alone. Node runs the file as it
 * is, with its types stripped, which the script asks for by a flag so that a Node older than the one
 * that does it unasked still runs it.
 * @module
 */
import { createHash } from 'node:crypto';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { inflateRawSync } from 'node:zlib';
import catalog from '../../catalog.json' with { type: 'json' };
import type { BootArgument, EngineBoot } from '../src/lib/engineBoot';

/** The site's package, whose `public/` Vite copies and whose `engines/` holds the site's own page for each app. */
const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

/** Where the builds go: the folder of the site's static files that Vite copies as it is. */
const ENGINES = path.join(SITE, 'public', 'engines');

/** The archives the repository carries itself. */
const CARRIED = path.join(SITE, 'engines', 'archives');

/** The folder of an archive that is a site of its own, and its page. */
const FRAMED = 'app/';
const FRAMED_PAGE = `${FRAMED}index.html`;

/** The file a fetched build is marked with: the pin it was fetched for and how it starts (`BUILD_MARK` in `src/lib/engineBoot.ts`). */
const MARK = 'build.json';

/** The release's own page, which is read for how the program starts and then left out. */
const RELEASE_PAGE = 'index.html';

/** Files of an archive the site does not serve: the app's own page, and what is written for other hosts. */
const LEFT_OUT = new Set([RELEASE_PAGE, '_headers', '.htaccess', 'HOSTING.md', 'README.md']);

/** The compressed copies a release may ship beside each file, which the host makes itself as it serves. */
const PRECOMPRESSED = /\.(br|gz)$/;

/** A path of plain names, each starting with a letter or a digit: nothing absolute, no parent, nothing hidden. */
const PLAIN_PATH = /^[A-Za-z0-9][A-Za-z0-9._-]*(\/[A-Za-z0-9][A-Za-z0-9._-]*)*$/;

/** The most a build may unpack to, in bytes: far over any release, far under a mistake. */
const UNPACKED_LIMIT = 512 * 1024 * 1024;

/** The signatures of a zip archive's records. */
const END_OF_DIRECTORY = 0x06054b50;
const DIRECTORY_ENTRY = 0x02014b50;
const LOCAL_ENTRY = 0x04034b50;

/** How a zip archive stores a file: as it is, or deflated. */
const STORED = 0;
const DEFLATED = 8;

/** The pin of an app's browser build, as the catalog gives it. */
interface Pin {
  /** The release's version. */
  version: string;
  /** The archive's SHA-256, in hexadecimal. */
  sha256: string;
}

const isPin = (value: unknown): value is Pin =>
  typeof value === 'object' && value !== null && 'version' in value && typeof value.version === 'string' && 'sha256' in value && typeof value.sha256 === 'string';

/** What a fetched build is marked with: how it starts, that the site's page frames it, or that it is a bank. */
type Mark = Pin & ({ boot: EngineBoot } | { framed: true } | { bank: true });

/** One file of a zip archive, as its directory lists it. */
interface Entry {
  /** The file's path in the archive. */
  name: string;
  /** How it is stored. */
  method: number;
  /** Its size as stored, in bytes. */
  stored: number;
  /** Its size unpacked, in bytes. */
  size: number;
  /** Where its record starts in the archive. */
  offset: number;
}

/**
 * Reads the directory of a zip archive.
 *
 * Only what a release's archive uses is read: one disk, sizes under four gigabytes, files stored
 * or deflated. Anything else is refused by what it finds.
 *
 * @param archive The archive.
 * @returns Its files.
 * @throws Error for bytes that are not such an archive.
 */
function entriesOf(archive: Buffer): Entry[] {
  // The directory's end is the archive's last record, before a comment of at most 65535 bytes.
  let end = archive.length - 22;
  const floor = Math.max(0, end - 0xffff);
  while (end >= floor && archive.readUInt32LE(end) !== END_OF_DIRECTORY) {
    end -= 1;
  }
  if (end < floor) {
    throw new Error('not a zip archive: its directory has no end');
  }
  const count = archive.readUInt16LE(end + 10);
  let at = archive.readUInt32LE(end + 16);
  const entries: Entry[] = [];
  for (let index = 0; index < count; index += 1) {
    if (archive.readUInt32LE(at) !== DIRECTORY_ENTRY) {
      throw new Error('not a zip archive: its directory is broken');
    }
    const nameLength = archive.readUInt16LE(at + 28);
    entries.push({
      method: archive.readUInt16LE(at + 10),
      stored: archive.readUInt32LE(at + 20),
      size: archive.readUInt32LE(at + 24),
      offset: archive.readUInt32LE(at + 42),
      name: archive.toString('utf8', at + 46, at + 46 + nameLength),
    });
    at += 46 + nameLength + archive.readUInt16LE(at + 30) + archive.readUInt16LE(at + 32);
  }
  return entries;
}

/**
 * Unpacks one file of a zip archive.
 *
 * @param archive The archive.
 * @param entry The file.
 * @returns Its bytes.
 * @throws Error for a record that is not where the directory says, a way of storing this does not
 * read, or bytes that do not unpack to the size listed.
 */
function unpacked(archive: Buffer, entry: Entry): Buffer {
  if (archive.readUInt32LE(entry.offset) !== LOCAL_ENTRY) {
    throw new Error(`${entry.name}: its record is not where the directory says`);
  }
  const start = entry.offset + 30 + archive.readUInt16LE(entry.offset + 26) + archive.readUInt16LE(entry.offset + 28);
  const stored = archive.subarray(start, start + entry.stored);
  if (entry.method !== STORED && entry.method !== DEFLATED) {
    throw new Error(`${entry.name}: stored in a way this does not read (${entry.method})`);
  }
  const bytes = entry.method === STORED ? stored : inflateRawSync(stored, { maxOutputLength: entry.size + 1 });
  if (bytes.length !== entry.size) {
    throw new Error(`${entry.name}: unpacks to ${bytes.length} bytes, not the ${entry.size} listed`);
  }
  return bytes;
}

/**
 * Reads an app's archive: the one the repository carries where it carries it, else from the folder
 * `MOODY_ENGINES_DIR` names where it is set, else from the app's release.
 *
 * @param name The archive's file name.
 * @param url Where the release has it.
 * @returns The archive.
 * @throws Error where it cannot be read.
 */
async function archiveOf(name: string, url: string): Promise<Buffer> {
  try {
    return await readFile(path.join(CARRIED, name));
  } catch (failure) {
    if (!(failure instanceof Error && 'code' in failure && failure.code === 'ENOENT')) {
      throw failure;
    }
  }
  const local = process.env.MOODY_ENGINES_DIR;
  if (local !== undefined && local !== '') {
    return readFile(path.join(local, name));
  }
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`${url} answered ${response.status}`);
  }
  return Buffer.from(await response.arrayBuffer());
}

/**
 * Whether a folder already holds the build a pin names.
 *
 * @param folder The app's folder.
 * @param pin The pin.
 * @returns Whether its mark names that pin and says how the build starts, or which other kind it is; a
 * folder fetched before marks said that is fetched again.
 */
async function holds(folder: string, pin: Pin): Promise<boolean> {
  try {
    const mark: unknown = JSON.parse(await readFile(path.join(folder, MARK), 'utf8'));
    return (
      typeof mark === 'object' &&
      mark !== null &&
      'version' in mark &&
      'sha256' in mark &&
      mark.version === pin.version &&
      mark.sha256 === pin.sha256 &&
      (('boot' in mark && typeof mark.boot === 'object' && mark.boot !== null) ||
        ('framed' in mark && mark.framed === true) ||
        ('bank' in mark && mark.bank === true))
    );
  } catch {
    return false;
  }
}

/**
 * The text of a page's module scripts, which is where a release's page starts its program.
 *
 * @param page The page.
 * @returns The scripts' text, joined.
 */
function moduleScripts(page: string): string {
  return [...page.matchAll(/<script\b[^>]*\btype=["']module["'][^>]*>([\s\S]*?)<\/script>/gi)]
    .map((match) => match[1] ?? '')
    .join('\n');
}

/**
 * The names a script gives the loader's exports it imports by name: `{ start, command }` of a
 * static import, or `{ default: init, start }` of an awaited dynamic one, each as the name the
 * script calls it by, mapped to the export's own name.
 *
 * @param script The script.
 * @returns The local name of each named export, other than the default.
 */
function namedImports(script: string): Map<string, string> {
  const lists = [
    /\bimport\s+[^'";{]*\{([^{}]*)\}\s*from\s*["']/.exec(script)?.[1],
    /\{([^{}]*)\}\s*=\s*await\s+import\(/.exec(script)?.[1],
  ];
  const names = new Map<string, string>();
  for (const list of lists) {
    for (const entry of (list ?? '').split(',')) {
      const [exported = '', local = exported] = entry.split(/\s+as\s+|\s*:\s*/).map((part) => part.trim());
      if (exported !== '' && exported !== 'default') {
        names.set(local, exported);
      }
    }
  }
  return names;
}

/**
 * Reads how a release's page starts its program.
 *
 * The page is read for the shapes the Craft apps' pages take, the ones wasm-bindgen's and Trunk's
 * builds write: the loader imported by a relative path, statically or by an awaited `import()`;
 * the program named by a relative path, handed to the loader's `init` or compiled by the page
 * first (`WebAssembly.compileStreaming`) and handed over compiled; an export of the loader called
 * to start it, with text or with what the page fetched beside the program; and what the page
 * assigns to the window (the compiled module, the loader's exports, a command interface made of
 * them) or dispatches on it. Anything else the page does is not carried over, and a page in which
 * a part of this cannot be found is refused, with what was missing.
 *
 * @param page The release's page.
 * @param files The paths the archive holds beside it.
 * @returns How the build starts.
 * @throws Error where the page does not say how in a way this reads.
 */
function bootOf(page: string, files: ReadonlySet<string>): EngineBoot {
  const script = moduleScripts(page);
  const loaderImport =
    /\bimport\s+([^'";]*?)\s+from\s+["']\.\/([^"'?]+\.js)["']/.exec(script) ??
    /\bimport\(\s*()["']\.\/([^"'?]+\.js)["']/.exec(script);
  const loader = loaderImport?.[2];
  const program = /["'](?:\.\/)?([^"'?\s]+\.wasm)["']/.exec(script)?.[1];
  const canvas = /<canvas\b[^>]*\bid=["']([^"']+)["']/i.exec(page)?.[1];
  if (loader === undefined || program === undefined || canvas === undefined) {
    throw new Error('its page does not say which files are the loader and the program, or which canvas it draws on');
  }
  for (const file of [loader, program]) {
    if (!files.has(file)) {
      throw new Error(`its page loads ${file}, which the archive does not hold`);
    }
  }
  const assigned = (value: string): string | null =>
    new RegExp(`(?:globalThis|window|self)\\.([\\w$]+)\\s*=\\s*${value.replace(/\$/g, '\\$')}\\s*;`).exec(script)?.[1] ??
    null;
  // The program is handed to `init` compiled where the page names a variable there and compiles it itself.
  const handed = /module_or_path\s*:\s*([A-Za-z_$][\w$]*)\s*[,}]/.exec(script)?.[1];
  const compile = handed !== undefined && handed !== 'new' && /WebAssembly\.compile(?:Streaming)?\(/.test(script);
  const namespace = /\*\s+as\s+([A-Za-z_$][\w$]*)/.exec(loaderImport?.[1] ?? '')?.[1];
  const api = /(?:globalThis|window)\.([\w$]+)\s*=\s*\{\s*([\w$\s,]*?)\s*\}\s*;/.exec(script);
  const fetched = [...script.matchAll(/\bfetch\(\s*["']\.\/([^"'?]+)["']\s*\)/g)]
    .map((match) => match[1] ?? '')
    .filter((file) => file !== program);
  const imported = namedImports(script);
  const calls = [...imported].flatMap(([local, exported]) => {
    const call = new RegExp(`(?<![\\w$.])${local.replace(/\$/g, '\\$')}\\(([^)]*)\\)`).exec(script);
    return call === null ? [] : [{ exported, args: call[1] ?? '' }];
  });
  if (calls.length > 1) {
    throw new Error(`its page calls more than one export of the loader (${calls.map((call) => call.exported).join(', ')})`);
  }
  const call = calls[0];
  let fetchedIndex = 0;
  const args = (call?.args ?? '')
    .split(',')
    .map((arg) => arg.trim())
    .filter((arg) => arg !== '')
    .map((arg): BootArgument => {
      const text = /^["']([^"']*)["']$/.exec(arg)?.[1];
      if (text !== undefined) {
        return { text };
      }
      // A value the page made itself is what it fetched beside the program, in the order fetched.
      const file = /^[A-Za-z_$][\w$]*$/.test(arg) ? fetched[fetchedIndex] : undefined;
      fetchedIndex += 1;
      if (file === undefined || !files.has(file)) {
        throw new Error(`its page starts the program with ${arg}, which is neither text nor a file the archive holds`);
      }
      return { file };
    });
  return {
    loader,
    program,
    canvas,
    compile,
    module: compile ? assigned(handed) : null,
    start: call === undefined ? null : { export: call.exported, args },
    bindings: namespace === undefined ? null : assigned(namespace),
    started: /dispatchEvent\(\s*new\s+CustomEvent\(\s*["']([^"']+)["']/.exec(script)?.[1] ?? null,
    api:
      api === null
        ? null
        : {
            global: api[1] ?? '',
            exports: (api[2] ?? '')
              .split(',')
              .map((name) => name.trim())
              .filter((name) => name !== ''),
          },
  };
}

/**
 * Checks that the site's own page for an app has the canvas the app's program draws on.
 *
 * @param id The app's identifier.
 * @param canvas The canvas's id.
 * @throws Error where the site has no page for the app, or its page has no such canvas.
 */
async function checkPage(id: string, canvas: string): Promise<void> {
  const page = await readFile(path.join(SITE, 'engines', id, 'index.html'), 'utf8').catch(() => '');
  if (![...page.matchAll(/<canvas\b[^>]*\bid="([^"]+)"/g)].some((match) => match[1] === canvas)) {
    throw new Error(`the site has no page engines/${id}/index.html with the canvas ${canvas} its program draws on`);
  }
}

/**
 * Writes the files of a build into the app's folder, its mark last so a fetch that stopped halfway
 * is fetched again.
 *
 * @param folder The app's folder, emptied first.
 * @param archive The archive.
 * @param files Its files to write, each with its path in the folder.
 * @param mark The build's mark.
 * @throws Error for files that unpack to more than a build is.
 */
async function install(
  folder: string,
  archive: Buffer,
  files: readonly { entry: Entry; plain: string }[],
  mark: Mark,
): Promise<void> {
  if (files.reduce((total, file) => total + file.entry.size, 0) > UNPACKED_LIMIT) {
    throw new Error(`${folder}: the archive unpacks to more than a build is`);
  }
  await rm(folder, { recursive: true, force: true });
  await mkdir(folder, { recursive: true });
  for (const { entry, plain } of files) {
    await mkdir(path.dirname(path.join(folder, plain)), { recursive: true });
    await writeFile(path.join(folder, plain), unpacked(archive, entry));
  }
  await writeFile(path.join(folder, MARK), `${JSON.stringify(mark)}\n`);
}

/**
 * The files of an archive that is a site of its own.
 *
 * @param name The archive's name.
 * @param entries Its files.
 * @returns Each with its path in the app's folder, `app/` kept.
 * @throws Error for a file outside `app/` or by a path that is not of plain names.
 */
function framedFiles(name: string, entries: readonly Entry[]): { entry: Entry; plain: string }[] {
  return entries.map((entry) => {
    if (!entry.name.startsWith(FRAMED) || !PLAIN_PATH.test(entry.name)) {
      throw new Error(`${name} holds ${entry.name}, which is not a plain path under ${FRAMED}`);
    }
    return { entry, plain: entry.name };
  });
}

/**
 * Reads an archive and holds it to its pin.
 *
 * @param name The archive's file name.
 * @param url Where the release has it.
 * @param pin The pin.
 * @returns The archive.
 * @throws Error where it cannot be read or is not the one pinned.
 */
async function pinned(name: string, url: string, pin: Pin): Promise<Buffer> {
  const archive = await archiveOf(name, url);
  const sha256 = createHash('sha256').update(archive).digest('hex');
  if (sha256 !== pin.sha256) {
    throw new Error(`${name} has the SHA-256 ${sha256}, not the ${pin.sha256} the catalog pins`);
  }
  return archive;
}

/**
 * Puts an app's recordings beside its build.
 *
 * @param id The app's identifier.
 * @param source The app's repository, whose releases would hold an archive the repository does not carry.
 * @param pin The pin.
 * @throws Error where the archive cannot be read, is not the one pinned, or holds a folder.
 */
async function fetchBank(id: string, source: string, pin: Pin): Promise<void> {
  const folder = path.join(ENGINES, `${id}-bank`);
  if (await holds(folder, pin)) {
    console.log(`engines: the bank of ${id} ${pin.version} is already here`);
    return;
  }
  const name = `${id}-bank-${pin.version}.zip`;
  const archive = await pinned(name, `${source}/releases/download/v${pin.version}/${name}`, pin);
  const files = entriesOf(archive).map((entry) => {
    if (!PLAIN_PATH.test(entry.name) || entry.name.includes('/')) {
      throw new Error(`${name} holds ${entry.name}, which is not a plain name`);
    }
    return { entry, plain: entry.name };
  });
  await install(folder, archive, files, { ...pin, bank: true });
  console.log(`engines: unpacked the bank of ${id} ${pin.version}, ${files.length} files`);
}

/**
 * Puts the pinned build of one app in its folder.
 *
 * @param id The app's identifier.
 * @param source The app's repository, whose releases hold the archive.
 * @param pin The pin.
 * @throws Error where the archive cannot be read, is not the one pinned, or is not a build.
 */
async function fetchEngine(id: string, source: string, pin: Pin): Promise<void> {
  const folder = path.join(ENGINES, id);
  if (await holds(folder, pin)) {
    console.log(`engines: ${id} ${pin.version} is already here`);
    return;
  }
  const name = `${id}-web-${pin.version}.zip`;
  const archive = await pinned(name, `${source}/releases/download/v${pin.version}/${name}`, pin);
  const top = `${id}-web-${pin.version}/`;
  const entries = entriesOf(archive);
  if (!entries.some((entry) => entry.name.startsWith(top)) && entries.some((entry) => entry.name === FRAMED_PAGE)) {
    const framed = framedFiles(name, entries);
    await install(folder, archive, framed, { ...pin, framed: true });
    console.log(`engines: fetched ${id} ${pin.version}, ${framed.length} files`);
    return;
  }
  const page = entries.find((entry) => entry.name === `${top}${RELEASE_PAGE}`);
  const files = entries.flatMap((entry) => {
    const plain = entry.name.startsWith(top) ? entry.name.slice(top.length) : '';
    return PLAIN_PATH.test(plain) && !LEFT_OUT.has(plain) && !PRECOMPRESSED.test(plain) && plain !== MARK
      ? [{ entry, plain }]
      : [];
  });
  if (page === undefined) {
    throw new Error(`${name} has no ${RELEASE_PAGE}: it is not a browser build`);
  }
  let boot: EngineBoot;
  try {
    boot = bootOf(unpacked(archive, page).toString('utf8'), new Set(files.map((file) => file.plain)));
  } catch (failure) {
    throw new Error(`${name}: ${failure instanceof Error ? failure.message : String(failure)}`, { cause: failure });
  }
  await checkPage(id, boot.canvas);
  await install(folder, archive, files, { ...pin, boot });
  console.log(`engines: fetched ${id} ${pin.version}, ${files.length} files`);
}

for (const app of catalog.apps) {
  if ('browser' in app && app.browser !== undefined && 'source' in app && typeof app.source === 'string') {
    await fetchEngine(app.id, app.source, app.browser);
    if ('bank' in app && isPin(app.bank)) {
      await fetchBank(app.id, app.source, app.bank);
    }
  }
}
