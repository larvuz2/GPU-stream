/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * When V42's three messages are typed and sent, read by the ad and by the recording of the game
 * (`game/shoot.ts`), which changes the game just after each send.
 * @module
 */
export const BEATS = {
  coins: { from: 2.5, sent: 3.3 },
  night: { from: 5.1, sent: 6.2 },
  jump: { from: 8.3, sent: 9.5 },
  /** When the end card takes over. */
  end: 13.7,
} as const;

/** When the jump button goes down for the big coin, in seconds. */
export const BIG = 10.7;

/** How long after a send the game changes. */
export const LANDS = 0.3;
