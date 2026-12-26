/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One film at a time: what a page's example videos do when a visitor starts another.
 * @module
 */

/** The part of a video element this module needs. */
export type Player = Pick<HTMLMediaElement, 'paused' | 'pause'>;

/**
 * Pauses every video but the one that just started, each where it stands, so a visitor can go back
 * to it.
 *
 * @param started The video that just started.
 * @param players The videos it plays among, itself included or not.
 */
export function pauseOthers(started: Player, players: Iterable<Player>): void {
  for (const player of players) {
    if (player !== started && !player.paused) {
      player.pause();
    }
  }
}
