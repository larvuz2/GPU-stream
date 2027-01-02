/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The interface the page puts on its window as `window.scoreroom`, in the shape the studio reads
 * every app's (`apiOf` in `studio/browserEngine.ts`): the control protocol's `request`, the file
 * table, imports by address, and the document in front.
 *
 * It is put there only once the program runs and the page has said `scoreroom:ready`, since the
 * studio takes an app that answers without saying so for one that never will.
 * @module
 */
import { APP, type Room } from './room';

/** The interface. */
export interface ScoreRoomApi {
  /** Says what the app is and runs on. */
  info(): { app: string; version: string; backend: string };
  /** Calls a method of the control protocol; rejects with a plain message. */
  request(method: string, params?: unknown): Promise<unknown>;
  /** Lists the files brought in and made. */
  files(): { path: string; size: number }[];
  /** Reads one of them. */
  readFile(path: string): Promise<Uint8Array<ArrayBuffer>>;
  /** Fetches a file and takes it in: a video as the film, a sound to paint with, a project opened. */
  importUrl(url: string, name: string): Promise<{ paths: string[]; items: Record<string, unknown>[]; errors: string[] }>;
  /** Takes a file as `<id>:open` does; gives `true` once it is queued. */
  openFile(name: string, bytes: Uint8Array<ArrayBuffer>): boolean;
  /** Describes the piece that is open. */
  docInspect(): Promise<{ title: string; path: string | null; dirty: boolean; revision: number }>;
}

/**
 * Makes the interface over a room.
 *
 * @param room The room.
 * @param version The build's version.
 * @returns The interface.
 */
export function studioApi(room: Room, version: string): ScoreRoomApi {
  return {
    info: () => ({ app: APP, version, backend: 'webaudio' }),
    request: (method, params) => room.request(method, params),
    files: () => room.listFiles(),
    readFile: (path) => room.readFile(path),
    importUrl: (url, name) => room.importUrl(url, name),
    openFile: (name, bytes) => {
      void room.open(name, bytes);
      return true;
    },
    docInspect: () => room.inspectDocument(),
  };
}

declare global {
  interface Window {
    /** The Score Room, once it runs. */
    scoreroom?: ScoreRoomApi;
  }
}
