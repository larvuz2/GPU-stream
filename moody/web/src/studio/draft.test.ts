/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the words in the message box (`draft.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: only what the person types counts as
 * typing, which stops a question's count, while words written into the box from outside do not; and
 * a change made from outside starts from the words as they are, and is told to who follows them.
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { draftStore } from './draft';

/**
 * Throws where something does not hold.
 *
 * @param holds Whether it does.
 * @param what What should, as a sentence.
 */
function check(holds: boolean, what: string): void {
  if (!holds) {
    throw new Error(what);
  }
}

const draft = draftStore('Make a');
const heard: string[] = [];
const stop = draft.subscribe(() => {
  heard.push(draft.text());
});
draft.type('Make a film');
check(draft.typed() === 1, 'What the person types counts as typing.');
draft.write((text) => `${text} of rain`);
draft.write('');
check(draft.typed() === 1, 'Words written from outside the box do not count as typing.');
stop();
draft.type('More');
check(heard.join('|') === 'Make a film|Make a film of rain|', 'Each change is told, until the listener stops.');
