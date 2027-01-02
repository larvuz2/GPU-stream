/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the files of an app's own that the library keeps (`keptFiles.ts`), which run under Node
 * with no page (`npm test -- keptFiles`).
 * @module
 */
import type { Asset } from '../lib/api';
import { KeptFiles } from './keptFiles';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

const files = new Map<string, string>([['Creation.html', '<p>one']]);
const attached: string[] = [];
let broken = false;
const kept = new KeptFiles(
  (name) => {
    const text = files.get(name);
    return text === undefined ? Promise.reject(new Error(`no ${name}`)) : Promise.resolve(new TextEncoder().encode(text));
  },
  async (file): Promise<Asset> => {
    if (broken) {
      throw new Error('full');
    }
    const text = await file.text();
    // The first file is the slowest, so that one asked for after it would be done before it.
    await new Promise((resolve) => setTimeout(resolve, attached.length === 0 ? 30 : 0));
    attached.push(text);
    const time = '2026-01-01';
    return { id: text, section: 'Cuts', name: file.name, tag: null, description: null, metadata: null, created_at: time, updated_at: time, media: [], thumbnail_url: null };
  },
);

const order: string[] = [];
const first = kept.keep('Creation.html').then((asset) => order.push(asset.id));
await Promise.resolve();
await new Promise((resolve) => setTimeout(resolve, 10));
files.set('Creation.html', '<p>two');
const second = kept.keep('Creation.html').then((asset) => order.push(asset.id));
await Promise.all([first, second]);
check(order.join() === '<p>one,<p>two', `a page changed since it was kept is kept as it is now, and the last answer is of the last bytes: ${order.join()}`);
check((await kept.keep('Creation.html')).id === '<p>two' && attached.length === 2, 'the same bytes are kept once however often they are asked for');
check((await kept.again('Creation.html')).id === '<p>two' && attached.slice(2).length === 1, 'an entry that left the library is made again');

files.set('Creation.html', '<p>three');
broken = true;
check((await kept.keep('Creation.html').catch((failure: unknown) => String(failure))) === 'Error: full', 'what the library does not take is said');
broken = false;
check((await kept.keep('Creation.html')).id === '<p>three', 'and is taken at the next asking');
