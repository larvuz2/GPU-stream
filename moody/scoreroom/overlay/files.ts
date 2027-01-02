/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where the program's files go and come from: the page around it, never a dialog or a download.
 *
 * The program saves a file by clicking an `<a download>` at a `blob:` address, and reads and writes
 * its session file through the desktop shell where one is on the window
 * (`ambientLiveDesktop.files`). This installs both: a download click is taken for the page around
 * it, and the shell's files are ours, so `saveSession` and `openSession` run the program's own
 * session code with no dialog. Only `files` is offered of the shell, so nothing else of the desktop
 * app appears.
 *
 * The program also reads a sound file the person gave it back through `fetch` of its `blob:`
 * address, which the site's content policy does not let a page connect to; the same record of
 * blobs answers that read here, so the policy needs no exception.
 *
 * An export of the piece says with its file how the piece lies in it ({@link lies}), as no other file does.
 *
 * Imported for its effect before the program's first render, which looks for the shell once.
 * @module
 */
import type { ScoreRoomFile, ScoreRoomPasses } from './contract';
import type { DesktopFiles, ReadFile, WrittenFile } from '@/pages/live/session-files';
import { sessionFileName, sessionNameOfFile } from '@/pages/live/session-file';

/** A file as it was asked for, before its bytes are read. */
interface Download {
  /** The name the program gave it. */
  name: string;
  /** Its contents. */
  blob: Blob;
}

/** The files asked for in one turn of the page. */
let together: Download[] = [];

/** Takes the files instead of the page's handler while a render runs. */
let collector: ((file: Download) => void) | null = null;

/** How the piece lies in each file exported of it. */
const pieces = new WeakMap<Blob, ScoreRoomPasses>();

/**
 * Notes that a file is an export of the piece.
 *
 * @param blob The file.
 * @param how How the piece lies in it.
 */
export function lies(blob: Blob, how: ScoreRoomPasses): void {
  pieces.set(blob, how);
}

/** The page's handler for files. */
let handler: ((files: ScoreRoomFile[]) => void) | null = null;

/** A session save in progress, which takes the next file written. */
let saving: ((file: ScoreRoomFile) => void) | null = null;

/** The session file the next open reads. */
let opening: ReadFile | null = null;

/** Sends what was asked for together to the handler. */
async function hand(): Promise<void> {
  const files = together;
  together = [];
  const read = await Promise.all(
    files.map(async ({ name, blob }): Promise<ScoreRoomFile> => {
      const piece = pieces.get(blob);
      return { name, bytes: new Uint8Array(await blob.arrayBuffer()), ...(piece === undefined ? {} : { piece }) };
    }),
  );
  handler?.(read);
}

/** Queues a file for the handler; those of one turn go together. */
function give(file: Download): void {
  if (together.length === 0) {
    setTimeout(() => void hand(), 0);
  }
  together.push(file);
}

/** Records each `blob:` address's blob, answers a `fetch` of one, and takes the click that would download it. */
function takeBlobs(): void {
  const blobs = new Map<string, Blob>();
  const create = URL.createObjectURL.bind(URL);
  const revoke = URL.revokeObjectURL.bind(URL);
  URL.createObjectURL = (source: Blob | MediaSource): string => {
    const url = create(source);
    if (source instanceof Blob) {
      blobs.set(url, source);
    }
    return url;
  };
  URL.revokeObjectURL = (url: string): void => {
    blobs.delete(url);
    revoke(url);
  };
  const fetched = window.fetch.bind(window);
  window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const blob = blobs.get(input instanceof Request ? input.url : String(input));
    return blob === undefined ? fetched(input, init) : Promise.resolve(new Response(blob, { headers: { 'content-type': blob.type } }));
  };
  const click = Reflect.get(HTMLAnchorElement.prototype, 'click');
  HTMLAnchorElement.prototype.click = function clicked(this: HTMLAnchorElement): void {
    const blob = this.download ? blobs.get(this.href) : undefined;
    if (blob === undefined) {
      click.call(this);
    } else if (collector !== null) {
      collector({ name: this.download, blob });
    } else {
      give({ name: this.download, blob });
    }
  };
}

/** The shell's files: written to the page around the program, read from what it handed over. */
const shell: DesktopFiles = {
  save({ name, bytes }): Promise<WrittenFile> {
    const file = { name: sessionFileName(name), bytes: new Uint8Array(bytes) };
    if (saving !== null) {
      saving(file);
      saving = null;
    } else {
      give({ name: file.name, blob: new Blob([file.bytes]) });
    }
    return Promise.resolve({ path: `/scoreroom/${file.name}`, name: sessionNameOfFile(file.name) });
  },
  open(): Promise<ReadFile | null> {
    const file = opening;
    opening = null;
    return Promise.resolve(file);
  },
  recent: () => Promise.resolve([]),
};

/** Sets the handler the files the program makes go to. */
export function setFileHandler(next: (files: ScoreRoomFile[]) => void): void {
  handler = next;
}

/**
 * Runs what writes files and returns them, without handing them to the page's handler.
 *
 * @param work What to run.
 * @returns What it answered, and the files it made.
 */
export async function collecting<T>(work: () => Promise<T>): Promise<{ answer: T; files: ScoreRoomFile[] }> {
  const caught: Download[] = [];
  collector = (file) => caught.push(file);
  try {
    const answer = await work();
    const files = await Promise.all(
      caught.map(async ({ name, blob }) => ({ name, bytes: new Uint8Array(await blob.arrayBuffer()) })),
    );
    return { answer, files };
  } finally {
    collector = null;
  }
}

/**
 * Has the program write its session file and returns it.
 *
 * @param write Runs the program's own save.
 * @returns The file, or `null` where the save wrote none.
 */
export async function savedSession(write: () => Promise<unknown>): Promise<ScoreRoomFile | null> {
  let file: ScoreRoomFile | null = null;
  saving = (written) => {
    file = written;
  };
  try {
    await write();
    return file;
  } finally {
    saving = null;
  }
}

/** The bytes the program's next open reads, under the file's name. */
export function offerSession(file: ScoreRoomFile): void {
  opening = {
    path: `/scoreroom/${file.name}`,
    name: sessionNameOfFile(file.name),
    bytes: new Uint8Array(file.bytes),
  };
}

takeBlobs();
Reflect.set(globalThis, 'ambientLiveDesktop', { files: shell });
