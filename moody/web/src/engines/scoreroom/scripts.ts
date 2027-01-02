/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The scripts that go into a page: the music kit (`soundmap/global.ts`) and, for a page that asks for them, its looks and mappings
 * (`soundmap/maps/global.ts`), with the camera
 * (`camera.ts`) on the stage and what runs the page by itself (`outside.ts`) where it leaves it.
 *
 * The page has no origin and may load nothing of this site, so it cannot load them: each is built to one classic
 * script, read here as text, and written into the page (`stagePage.ts`). Under `vite dev` they are
 * modules that cannot be written in, so the stage needs a built site.
 * @module
 */
import kitUrl from '../../soundmap/global.ts?worker&url';
import mapsUrl from '../../soundmap/maps/global.ts?worker&url';
import cameraUrl from './camera.ts?worker&url';
import outsideUrl from './outside.ts?worker&url';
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
  scripts ??= Promise.all([read(kitUrl), read(mapsUrl), read(cameraUrl), read(outsideUrl)]).then(
    ([kit, maps, camera, outside]) => ({ kit, maps, camera, outside }),
    (failure: unknown) => {
      scripts = null;
      throw failure;
    },
  );
  return scripts;
}
