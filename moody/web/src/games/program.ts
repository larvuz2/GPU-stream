/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The text of the Three.js game's program, which the studio posts into the game frame as `boot`.
 *
 * The frame runs the program as one inline classic script under a policy that fetches nothing
 * (`bridge.ts`), so the program has to be a single self-contained file: the game
 * (`sandbox/main.ts`), three, and its glTF loader in one IIFE, with no import, dynamic or static.
 * Vite builds exactly that from a `?worker&url` import: a worker entry is bundled on its own
 * (`worker.format: 'iife'` in `vite.config.ts`), cannot share chunks with the pages, and is
 * emitted under `assets/` with a content hash in its name, so the site's long cache keeps it until
 * the program changes. The program never runs as a worker; the import is only Vite's way to emit
 * one bundled, hashed file and give back its URL.
 *
 * Under `vite dev` that URL serves the entry as an ES module that imports three from the dev
 * server, which the frame can neither parse as a classic script nor fetch from, so the game does
 * not start there: its frame stays dark. Run `npm run build` and `vite preview` to play it.
 *
 * The text is fetched once per page, from the site's own origin (the page's content policy has to
 * let it connect there, as it does for the site's other files), and shared by every frame the
 * page boots.
 * @module
 */
import programUrl from './sandbox/main.ts?worker&url';

/** The one fetch of the program this page makes, once something has asked for it. */
let program: Promise<string> | null = null;

/**
 * Fetches the program's text, once per page.
 *
 * A failed fetch is not kept, so a later call tries again (after the network comes back, say).
 *
 * @returns The program as the frame's `boot` carries it.
 * @throws An `Error` where the site does not answer with the program.
 */
export function loadProgram(): Promise<string> {
  program ??= fetchProgram().catch((error: unknown) => {
    program = null;
    throw error;
  });
  return program;
}

/**
 * Fetches the program's text from the site.
 *
 * @returns The program.
 * @throws An `Error` carrying the answer's `status` where it is not a success, which tells a
 *   program the site no longer has (a 404, after an update replaced the hashed file under an open
 *   page) from a site that is failing.
 */
async function fetchProgram(): Promise<string> {
  const response = await fetch(programUrl);
  if (!response.ok) {
    throw Object.assign(new Error('The game could not be loaded.'), { status: response.status });
  }
  return response.text();
}
