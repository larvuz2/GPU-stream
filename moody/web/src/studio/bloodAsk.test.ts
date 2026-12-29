/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the line the composer's Blood toggle adds (`bloodAsk.ts`): it is the message's last,
 * it is not added to words that already name the language, and the ordinary word does not count as
 * naming it. A failure throws, so the run exits with an error.
 * @module
 */
import { BLOOD_LINE, namesBlood, withBlood } from './bloodAsk';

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

check(withBlood('A neon tunnel that moves to my song  \n') === `A neon tunnel that moves to my song\n${BLOOD_LINE}`, 'the line is the last');
check(withBlood('') === BLOOD_LINE, 'files alone are sent with the line');
check(withBlood(withBlood('A tunnel')) === withBlood('A tunnel'), 'the line is added once');

for (const named of ['Use Blood for this', 'make it in Blood', 'built with the Blood language', 'a blood lang scene', 'keep using Blood.', BLOOD_LINE]) {
  check(namesBlood(named) && withBlood(named) === named, `names the language: ${named}`);
}
for (const word of ['a blood moon over the sea', 'a message written in blood', 'Blood', 'a poster for the film There Will Be Blood', 'in Blood Red', 'use blood-red light', 'with Blood-orange neon']) {
  check(!namesBlood(word) && withBlood(word).endsWith(BLOOD_LINE), `only the word: ${word}`);
}
