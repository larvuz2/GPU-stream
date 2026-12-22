/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what a paste into the message box becomes (`pastedText.ts`), which run under Node with
 * no page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/pastedText.test.ts --file /tmp/pasted-text-test.mjs --platform node
 * node /tmp/pasted-text-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { PASTE_AS_FILE_AFTER, pastedTextFile } from './pastedText';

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
 * Fails a check unless two values are written the same as JSON.
 *
 * @param actual What the code gave.
 * @param wanted What it should give.
 * @param message What failed.
 * @throws Error Where they differ.
 */
function same(actual: unknown, wanted: unknown, message: string): void {
  const [one, two] = [JSON.stringify(actual), JSON.stringify(wanted)];
  if (one !== two) {
    throw new Error(`${message}: ${one} is not ${two}`);
  }
}

/** A line of invented notes, repeated to make a paste of any length. */
const LINE = 'Reference: the harbor at dawn, wide, slow push in.\n';

/**
 * A paste of exactly so many characters.
 *
 * @param length How many.
 * @returns The text.
 */
function pasteOf(length: number): string {
  return LINE.repeat(Math.ceil(length / LINE.length)).slice(0, length);
}

check('a paste at the limit stays in the box and one past it becomes a file', () => {
  same(pastedTextFile(pasteOf(PASTE_AS_FILE_AFTER), []), null, 'at the limit');
  same(pastedTextFile(pasteOf(PASTE_AS_FILE_AFTER + 1), []), 'pasted-text.txt', 'one past it');
});

check('a short paste stays in the box whatever is attached', () => {
  same(pastedTextFile('Make it warmer.', ['pasted-text.txt']), null, 'a short paste');
});

check('each further pasted text of a message takes the next free name', () => {
  const long = pasteOf(PASTE_AS_FILE_AFTER * 2);
  same(pastedTextFile(long, ['storyboard.png']), 'pasted-text.txt', 'a file of another name leaves the first free');
  same(pastedTextFile(long, ['pasted-text.txt']), 'pasted-text-2.txt', 'the second');
  same(pastedTextFile(long, ['pasted-text.txt', 'pasted-text-2.txt']), 'pasted-text-3.txt', 'the third');
  same(pastedTextFile(long, ['pasted-text-2.txt']), 'pasted-text.txt', 'a name freed by a removed chip is taken again');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
