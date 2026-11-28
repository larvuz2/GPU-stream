/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Fetches the builds of the apps that run in the browser, before the site is built or served.
 *
 * An app whose catalog entry has `browser` (FilmCraft) ships a build of itself for the browser
 * with each release: `<id>-web-<version>.zip` among the release's files at its `source`, a static
 * folder with the program as WebAssembly and the script that loads it. The site serves that
 * folder from its own origin (`/engines/<id>/`), which is what lets the studio page frame the
 * app, hand it the project's files, and call its commands (`src/studio/BrowserEngine.tsx`). The
 * build is far too large to keep in the repository and is not the site's own work, so it is
 * taken here, by the version and the hash the catalog pins, into `public/engines/<id>/`, which
 * Vite copies into the site as it is.
 *
 * The archive is believed only by its SHA-256, the one the release's own `SHA256SUMS.txt` lists,
 * so a build of the site carries exactly the program the catalog names or fails. Of the archive,
 * the files of its one folder are taken, each by a path of plain names, so none can land outside
 * the app's folder: its page is left out, since the site's own stands in its place
 * (`engines/<id>/index.html`, a page with no inline script, which the site's content policy
 * requires), and so are the sample server rules and the notes for people hosting it. The
 * licenses and the notice it ships are kept beside the program, as its licenses ask.
 *
 * A folder already holding the pinned build is left alone, so only the first build and a build
 * after the pin moved download anything. Where there is no network, `MOODY_ENGINES_DIR` names
 * a folder that holds the archives; they are checked by the same hash.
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

/** Where the builds go: the folder of the site's static files that Vite copies as it is. */
const ENGINES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'public', 'engines');

/** The file a fetched build is marked with: the pin it was fetched for. */
const MARK = 'build.json';

/** Files of an archive the site does not serve: the app's own page, and what is written for other hosts. */
const LEFT_OUT = new Set(['index.html', '_headers', '.htaccess', 'HOSTING.md', 'README.md']);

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
 * Reads an app's archive: from the folder `MOODY_ENGINES_DIR` names where it is set, else from
 * the app's release.
 *
 * @param name The archive's file name.
 * @param url Where the release has it.
 * @returns The archive.
 * @throws Error where it cannot be read.
 */
async function archiveOf(name: string, url: string): Promise<Buffer> {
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
 * @returns Whether its mark names that pin.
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
      mark.sha256 === pin.sha256
    );
  } catch {
    return false;
  }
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
  const archive = await archiveOf(name, `${source}/releases/download/v${pin.version}/${name}`);
  const sha256 = createHash('sha256').update(archive).digest('hex');
  if (sha256 !== pin.sha256) {
    throw new Error(`${name} has the SHA-256 ${sha256}, not the ${pin.sha256} the catalog pins`);
  }
  const top = `${id}-web-${pin.version}/`;
  const files = entriesOf(archive).flatMap((entry) => {
    const plain = entry.name.startsWith(top) ? entry.name.slice(top.length) : '';
    return PLAIN_PATH.test(plain) && !LEFT_OUT.has(plain) && plain !== MARK ? [{ entry, plain }] : [];
  });
  const program = `${id}_web_bg.wasm`;
  if (!files.some((file) => file.plain === program) || !files.some((file) => file.plain === `${id}_web.js`)) {
    throw new Error(`${name} holds no ${program} with its ${id}_web.js: it is not a browser build`);
  }
  if (files.reduce((total, file) => total + file.entry.size, 0) > UNPACKED_LIMIT) {
    throw new Error(`${name} unpacks to more than a build is`);
  }
  await rm(folder, { recursive: true, force: true });
  await mkdir(folder, { recursive: true });
  for (const { entry, plain } of files) {
    await mkdir(path.dirname(path.join(folder, plain)), { recursive: true });
    await writeFile(path.join(folder, plain), unpacked(archive, entry));
  }
  // Written last, so a fetch that stopped halfway is fetched again.
  await writeFile(path.join(folder, MARK), `${JSON.stringify(pin)}\n`);
  console.log(`engines: fetched ${id} ${pin.version}, ${files.length} files`);
}

for (const app of catalog.apps) {
  if ('browser' in app && app.browser !== undefined && 'source' in app && typeof app.source === 'string') {
    await fetchEngine(app.id, app.source, app.browser);
  }
}
