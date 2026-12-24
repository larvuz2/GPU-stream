/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the look library as the card reads it (`library.ts`) and of a look picker's value
 * (`studio/ui/values.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: a frame offered and then listed again
 * behind it, or missing from both; a search that matches on one of the words and not all; a card
 * that opens with nothing picked, or with an identifier where a name should be; and an answer that
 * reads in words without its parts. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/looks/library.test.ts --file /tmp/look-test.mjs --platform node
 * node /tmp/look-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { isLookValue, lookWords, STARTS } from '../studio/ui/values';
import { framesOf, LOOKS, restOf, searchFrames } from './library';

/**
 * Fails the run unless a behavior holds.
 *
 * @param held Whether it does.
 * @param behavior The behavior, as a sentence.
 * @throws Where it does not.
 */
function check(held: boolean, behavior: string): void {
  if (!held) {
    throw new Error(`Not true: ${behavior}`);
  }
}

const offered = framesOf('light', ['lt-low-key-place', 'lt-window-person', 'lt-low-key-place', 'cl-amber-place', 'nothing']);
check(
  offered.map((frame) => frame.id).join() === 'lt-low-key-place,lt-window-person',
  'the frames a card offers keep its order, each once, and only those of the tab',
);

const rest = restOf('light', offered, 'person');
check(
  rest.length === LOOKS.light.length - offered.length && rest.every((frame) => !offered.includes(frame)),
  'every frame is either offered or behind Show more, never both',
);
const firstOther = rest.findIndex((frame) => frame.scene === 'place');
check(rest.slice(firstOther).every((frame) => frame.scene === 'place'), 'the frames of the card’s scene come first');

const moonlight = searchFrames(LOOKS.light, '  MOON night ');
check(
  moonlight.length > 0 && moonlight.every((frame) => frame.kind === 'lt-moonlight'),
  'a search finds the frames that hold every word, in any case',
);
check(searchFrames(LOOKS.light, 'moon zzz').length === 0, 'a word no frame has leaves nothing');
check(searchFrames(LOOKS.light, ' ').length === LOOKS.light.length, 'an empty search leaves everything');

const node = {
  type: 'look_picker' as const,
  path: 'root',
  children: [],
  props: {
    styles: ['mf-cinematic', 'mf-anime'],
    colors: ['cl-amber-place'],
    names: { 'mf-cinematic': 'Cinematic', 'cl-amber-place': 'Warm amber' },
  },
};
const start = STARTS.look_picker(node);
check(
  isLookValue(start) && start.style?.id === 'mf-cinematic' && start.color?.name === 'Warm amber' && !('light' in start),
  'a card opens with the first of each list it has picked, under its name, and no part it lacks',
);
check(lookWords(start) === 'Style: Cinematic · Color: Warm amber', 'an answer reads as its parts by name');
check(
  lookWords({ own: { line: 'grainy' }, light: { id: 'lt-window-person', name: 'Window light' } }) ===
    'Style: my own, “grainy” · Lighting: Window light',
  'a style of the person’s own stands where the style would',
);
check(!isLookValue({ light: 'lt-window-person' }) && !isLookValue(null), 'anything else is no look');
