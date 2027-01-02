/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks that what a page loads at its first showing is loaded once, and again only when asked (`offering.ts`; `npm test -- scoreroom/offering`). A failure throws.
 * @module
 */
import { Offering } from './offering';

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

const turn = (): Promise<void> => new Promise((resolve) => setTimeout(resolve));
let asked = 0;
let gone = true;
const shown: string[] = [];
const offering = new Offering<string>(
  () => {
    asked += 1;
    return gone ? Promise.reject(new Error('no connection')) : Promise.resolve('moods');
  },
  (what) => {
    shown.push(what);
  },
  () => {
    shown.push('failed');
    // The page is drawn again to say so, and asks again as it is.
    offering.offer();
  },
);
for (let draw = 0; draw < 50; draw += 1) {
  offering.offer();
  await turn();
}
check(asked === 1 && shown.join() === 'failed', `what does not load is asked for once, however often the page is drawn: ${asked}`);
offering.again();
offering.again();
await turn();
check(asked === 2 && shown.join() === 'failed,failed', 'a press asks once more');
gone = false;
offering.again();
await turn();
offering.offer();
offering.again();
await turn();
check(asked === 3 && shown.at(-1) === 'moods', 'and what loads is shown, and not asked for again');
