/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of when a project is marked seen while it is open (`presence.ts`), under Node with a clock
 * the test moves.
 *
 * They hold that the marks come only while the page is in view and was used lately, so a tab left
 * open on a desk stops counting as somebody there, and that stopping takes everything down.
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/presence.test.ts --file /tmp/presence-test.mjs --platform node
 * node /tmp/presence-test.mjs
 * ```
 * @module
 */
import { keepPresence, PRESENCE_EVERY_MS, PRESENCE_WINDOW_MS, type PresenceHost } from './presence';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

let now = 0;
let visible = true;
let ended = false;
/** What the rule asked to have run, and the time it runs next. */
const timers: { at: number; ms: number; run: () => void }[] = [];
const target = new EventTarget();
const host: PresenceHost = {
  now: () => now,
  visible: () => visible,
  target,
  every: (ms, run) => {
    timers.push({ at: now + ms, ms, run });
    return () => {
      ended = true;
    };
  },
};

/**
 * Moves the clock on, running what falls due.
 *
 * @param ms How far.
 */
function pass(ms: number): void {
  const until = now + ms;
  for (const timer of timers) {
    while (!ended && timer.at <= until) {
      now = timer.at;
      timer.at += timer.ms;
      timer.run();
    }
  }
  now = until;
}

let marks = 0;
const presence = keepPresence(host, () => {
  marks += 1;
});

pass(3 * PRESENCE_EVERY_MS);
expect(marks === 0, 'a page nobody touched marks nothing');

target.dispatchEvent(new Event('keydown'));
pass(PRESENCE_WINDOW_MS * 3);
const whileThere = Math.floor((PRESENCE_WINDOW_MS - 1) / PRESENCE_EVERY_MS);
expect(marks >= 1 && marks <= whileThere + 1, `marks stop once the person has been idle: ${String(marks)}`);
expect(!presence.here(), 'and they no longer count as there');

marks = 0;
visible = false;
target.dispatchEvent(new Event('pointermove'));
pass(PRESENCE_EVERY_MS);
expect(marks === 0, 'a hidden page marks nothing, however it is used');

visible = true;
target.dispatchEvent(new Event('scroll'));
target.dispatchEvent(new Event('touchstart'));
expect(presence.here(), 'a finger is the person');
pass(PRESENCE_EVERY_MS);
expect(marks === 1, 'and the next mark follows');

presence.stop();
target.dispatchEvent(new Event('keydown'));
pass(PRESENCE_EVERY_MS * 2);
expect(marks === 1 && ended, 'stopping ends the marks');

console.log('presence checks passed');
