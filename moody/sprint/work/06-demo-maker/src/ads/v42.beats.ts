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
  coins: { from: 0.4, sent: 1.7 },
  night: { from: 3.9, sent: 5.3 },
  jump: { from: 8.4, sent: 9.9 },
  /** When the end card takes over. */
  end: 14.6,
} as const;

/** How long after a send the game changes. */
export const LANDS = 0.3;
