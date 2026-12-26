/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Loads an ad by name in Node, for the command-line tools.
 * @module
 */
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import type { AdConfig, AdModule } from './config.ts';
import { timingsOf } from './script.ts';

/** Whether a module exports an ad. */
function isAdModule(value: unknown): value is AdModule {
  return typeof value === 'object' && value !== null && 'words' in value && typeof value.words === 'string' && 'default' in value && typeof value.default === 'function';
}

/**
 * The ad of `ads/<name>.ts`, timed to the recording under the media folder.
 *
 * @param words A word times' file to use instead of the ad's own.
 * @returns The ad, and the word times' file it was timed to.
 * @throws Where that module exports no ad, or the recording lacks a line.
 */
export async function loadAd(name: string, media: string, words?: string): Promise<{ ad: AdConfig; words: string }> {
  const module: unknown = await import(`./ads/${name}.ts`);
  if (!isAdModule(module)) {
    throw new Error(`ads/${name}.ts does not export an ad.`);
  }
  const file = path.resolve(media, words ?? module.words);
  return { ad: module.default(timingsOf(JSON.parse(await readFile(file, 'utf8')))), words: file };
}
