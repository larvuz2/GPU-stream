/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what a card's inputs are called (`answer.ts`) and of what a question's countdown tells
 * assistive technology (`decide.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: an input the agent sent without a label
 * takes the heading of the section it alone fills, never its id, while a heading over several
 * inputs names none of them; a look locked in reads as its question and its parts; and the
 * countdown's live region holds a count only while it is being said, so the page never carries a
 * second, stale count beside the one on screen. The package has
 * no test runner, so the file runs as a bundle; the components' registry splits it and imports
 * style sheets and the PDF viewer's worker by its address (`?url`), which Node has no use for:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/ui/answer.test.ts --dir /tmp/answer-test --platform node --module-types .css:empty --external 'pdfjs-dist/build/pdf.worker.min.mjs?url'
 * node /tmp/answer-test/answer.test.js
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { countdownText, picksLook, spokenText, SAY_AGAIN_SECONDS } from '../decide';
import { describeAnswer, inputNames } from './answer';
import { readTree } from './tree';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Fails a check unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): asserts condition {
  if (!condition) {
    throw new Error(message);
  }
}

/**
 * A recording slot as the own-voice card sends it, with no label of its own.
 *
 * @param id The slot's id.
 * @returns The component.
 */
function slot(id: string): Record<string, unknown> {
  return { type: 'upload', id, accept: 'audio', record: true };
}

check('a card that asks a look never counts down, whatever an old event carries', () => {
  expect(picksLook(['stack', 'text', 'look_picker']) && picksLook(['style_picker']), 'a look or style picker asks a look');
  expect(!picksLook(['stack', 'pick', 'field']), 'a simple question is no look');
});

check('an unlabeled input takes the heading of the section it alone fills', () => {
  const root = readTree({
    type: 'stack',
    children: ['Calm', 'Excited'].map((label, index) => ({
      type: 'stack',
      label,
      children: [{ type: 'text', text: 'Read this aloud.' }, slot(`para_${String(index + 1)}`)],
    })),
  });
  expect(root !== null, 'the card reads');
  const names = inputNames(root);
  expect(names.get('para_1') === 'Calm', `para_1 is called "${names.get('para_1') ?? ''}", not Calm`);
  expect(names.get('para_2') === 'Excited', `para_2 is called "${names.get('para_2') ?? ''}", not Excited`);
});

check('a heading over several inputs names none of them, and an input’s own label wins', () => {
  const root = readTree({
    type: 'stack',
    label: 'Voices',
    children: [slot('para_1'), { ...slot('para_2'), label: 'Second take' }],
  });
  expect(root !== null, 'the card reads');
  const names = inputNames(root);
  expect(names.get('para_1') !== 'Voices', 'a shared heading is not one input’s name');
  expect(names.get('para_2') === 'Second take', 'the input’s own label wins');
});

check('a look locked in reads as its question and its parts, with no name of the input between', () => {
  const said = describeAnswer(
    {
      ui_id: 'a1',
      title: 'How should it look?',
      kind: 'components',
      spec: { type: 'look_picker', id: 'look', scene: 'place', lights: ['lt-blue-hour-place'] },
      submit: 'Use this look',
      waits: true,
      media: [],
    },
    { look: { light: { id: 'lt-blue-hour-place', name: 'Blue hour' }, color: { id: 'cl-amber-place', name: 'Warm amber' } } },
  );
  expect(said === 'Locked in How should it look? Lighting: Blue hour · Color: Warm amber.', `it reads "${said}"`);
});

check('the countdown’s live region is emptied between sayings', () => {
  const first = 60;
  expect(countdownText('Cut to black', 42) === 'Using “Cut to black” in 42 s', 'the count names exactly what will be used');
  expect(spokenText('the end card', first, first) === countdownText('the end card', first), 'the count is said as it starts');
  expect(spokenText('the end card', first - 5, first) === '', 'the said count does not stay beside the one on screen');
  expect(spokenText('the end card', SAY_AGAIN_SECONDS, first) === countdownText('the end card', SAY_AGAIN_SECONDS), 'the count is said again near the end');
  expect(spokenText('the end card', SAY_AGAIN_SECONDS - 5, first) === '', 'and then emptied again');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
