/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what is loaded at its first asking (`late.ts`) (`npm test -- scoreroom/late`). A failure throws.
 * @module
 */
import { late } from './late';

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

let loads = 0;
const thing = late(() => {
  loads += 1;
  return loads === 1 ? Promise.reject(new Error('offline')) : Promise.resolve(loads);
});
check(loads === 0, 'nothing is loaded before it is asked for');
check((await thing().catch((failure: unknown) => String(failure))) === 'Error: offline', 'a load that fails says so');
check((await Promise.all([thing(), thing()])).join() === '2,2' && (await thing()) === 2, 'and is tried again at the next asking, then kept');
