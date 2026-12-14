/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Whether a video may start by itself, which every page that plays one asks the same way: not
 * where the visitor asked for less motion or to save data. A video that may not start waits for
 * the visitor's own press.
 * @module
 */

/**
 * Whether a video may start by itself: not where the visitor asked for less motion or to save data.
 *
 * @returns `true` where autoplay is welcome.
 */
export function mayAutoplay(): boolean {
  const saveData = 'connection' in navigator && isSaveData(navigator.connection);
  return !saveData && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Reads the Network Information API's data-saver flag, which not every browser has.
 *
 * @param connection The value of `navigator.connection`.
 * @returns `true` where the visitor turned on a data saver.
 */
function isSaveData(connection: unknown): boolean {
  return typeof connection === 'object' && connection !== null && 'saveData' in connection && connection.saveData === true;
}
