/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * When the program started, read before anything else of it runs.
 *
 * The program's entry imports this module first, and a bundle runs modules in the order they are
 * first imported, so the time is taken before three and the game set themselves up: the `ready`
 * message's milliseconds then count the whole start, not only its last part.
 * @module
 */

/** `performance.now()` at the program's start. */
export const STARTED = performance.now();
