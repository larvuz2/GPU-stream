/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The two scripts that go into every page on the stage: the music kit (`soundmap/global.ts`) and
 * the camera (`camera.ts`).
 *
 * The page has no origin and no network, so it cannot load them: each is built to one classic
 * script, read here as text, and written into the page (`stagePage.ts`). Under `vite dev` they are
 * modules that cannot be written in, so the stage needs a built site.
 * @module
 */
import kitUrl from '../../soundmap/global.ts?worker&url';
import cameraUrl from './camera.ts?worker&url';
import type { Scripts } from './stagePage';

let scripts: Promise<Scripts> | null = null;

/**
 * Fetches the scripts, once.
 *
 * @returns Their text.
 * @throws Error where the site does not answer with them.
 */
export function loadScripts(): Promise<Scripts> {
  const read = async (address: string): Promise<string> => {
    const response = await fetch(address);
    if (!response.ok) {
      throw new Error(`The stage could not be loaded: the site answered ${response.status}.`);
    }
    return response.text();
  };
  scripts ??= Promise.all([read(kitUrl), read(cameraUrl)]).then(
    ([kit, camera]) => ({ kit, camera }),
    (failure: unknown) => {
      scripts = null;
      throw failure;
    },
  );
  return scripts;
}
