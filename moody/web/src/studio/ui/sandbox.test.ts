/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the shell a page writes around a card's document (`sandbox.ts`), which run under Node
 * with no page.
 *
 * They hold what a plausible change could break unseen: the card's frame is delegated Web MIDI, and
 * stays sandboxed to scripts alone. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/ui/sandbox.test.ts --file /tmp/sandbox-test.mjs --platform node
 * node /tmp/sandbox-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { shellDocument } from './sandbox';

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

const frame = /<iframe [^>]*>/.exec(shellDocument('<p></p>', "default-src 'none'", 'Pads'))?.[0] ?? '';
check(frame.includes(' allow="midi" '), "the card's frame is delegated MIDI");
check(frame.includes(' sandbox="allow-scripts" '), "the card's frame is sandboxed to scripts alone");
