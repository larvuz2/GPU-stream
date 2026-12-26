/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks that one example video plays at a time (`oneFilm.ts`), which run under Node with no page.
 * The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/site/oneFilm.test.ts --file /tmp/one-film-test.mjs --platform node
 * node /tmp/one-film-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { pauseOthers, type Player } from './oneFilm';

/** A video that remembers how often it was paused. */
class Film implements Player {
  /** Whether it is paused. */
  paused = true;
  /** How often it was told to pause. */
  pauses = 0;

  /** Pauses it, as the browser's does. */
  pause(): void {
    this.paused = true;
    this.pauses += 1;
  }
}

/**
 * Throws when a check fails.
 *
 * @param held Whether the check held.
 * @param said What was to hold.
 * @throws Error When it did not.
 */
function check(held: boolean, said: string): void {
  if (!held) {
    throw new Error(said);
  }
}

const first = new Film();
const second = new Film();
const third = new Film();
const films = [first, second, third];

first.paused = false;
pauseOthers(first, films);
check(films.every((film) => film.pauses === 0), 'the first film to start pauses nothing');

second.paused = false;
pauseOthers(second, films);
check(first.pauses === 1 && second.pauses === 0, 'starting a second film pauses the first and leaves the second playing');
check(third.pauses === 0, 'a film that was not playing is left alone');
