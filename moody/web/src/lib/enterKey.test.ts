/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of which key press sends a message (`sendsOnEnter` in `enterKey.ts`), which run under Node
 * with no page: on a touch screen a plain return never sends, with a mouse it does, and on neither
 * does Shift+Enter or an input method's Enter. The package has no test runner, so the file runs as
 * a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/enterKey.test.ts --file /tmp/enter-key-test.mjs --platform node
 * node /tmp/enter-key-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { sendsOnEnter } from './enterKey';

/** A plain press of Enter. */
const ENTER = { key: 'Enter', shiftKey: false, ctrlKey: false, metaKey: false, nativeEvent: { isComposing: false } };

/** Each press, and whether it sends with a mouse and on a touch screen. */
const PRESSES = [
  { name: 'Enter', press: ENTER, mouse: true, touch: false },
  { name: 'Ctrl+Enter', press: { ...ENTER, ctrlKey: true }, mouse: true, touch: true },
  { name: 'Command+Enter', press: { ...ENTER, metaKey: true }, mouse: true, touch: true },
  { name: 'Shift+Enter', press: { ...ENTER, shiftKey: true }, mouse: false, touch: false },
  { name: "an input method's Enter", press: { ...ENTER, nativeEvent: { isComposing: true } }, mouse: false, touch: false },
  { name: 'a letter', press: { ...ENTER, key: 'a' }, mouse: false, touch: false },
];

for (const touch of [false, true]) {
  Object.assign(globalThis, { window: { matchMedia: () => ({ matches: touch }) } });
  for (const { name, press, ...sends } of PRESSES) {
    if (sendsOnEnter(press) !== (touch ? sends.touch : sends.mouse)) {
      throw new Error(`${name} ${touch ? 'on a touch screen' : 'with a mouse'} is wrong`);
    }
  }
}
