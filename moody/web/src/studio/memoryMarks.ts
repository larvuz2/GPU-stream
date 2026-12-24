/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What this browser keeps about the `memory` events of a conversation (`MemoryLine.tsx`): which
 * changes the person undid, and the change each line stands for since a comment or a Keep, in
 * `localStorage` under the project and the event. It is kept per browser rather than per account,
 * since the log records neither; a browser that keeps no storage shows what was done until the
 * conversation is drawn again.
 * @module
 */

/**
 * Reads what this browser keeps about a `memory` event: that it was undone, or the change made since.
 *
 * @param key The full storage key.
 * @returns The value kept, or `null` for none, or where the browser keeps no storage.
 */
export function readMark(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

/**
 * Keeps a value about a `memory` event in this browser, or forgets it.
 *
 * @param key The full storage key.
 * @param value The value, or `null` to forget it.
 */
export function writeMark(key: string, value: string | null): void {
  try {
    if (value === null) {
      window.localStorage.removeItem(key);
    } else {
      window.localStorage.setItem(key, value);
    }
  } catch {
    // A browser that keeps no storage still shows what was done until the line is drawn again.
  }
}

