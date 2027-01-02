/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Waiting for work of another window or of the network, and wording how it failed.
 * @module
 */
import { isRecord, isString } from '../lib/narrow';

/**
 * Words what went wrong for the agent or the person.
 *
 * An error the app threw is one of its own window's, which this window's `Error` does not
 * recognize, so it is read by its message rather than by what it is an instance of.
 *
 * @param failure What was thrown.
 * @returns Its message.
 */
export function wordsOf(failure: unknown): string {
  return isRecord(failure) && isString(failure.message) ? failure.message : String(failure);
}

/**
 * Waits.
 *
 * @param milliseconds How long.
 * @returns A promise that resolves then.
 */
export function pause(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

/**
 * Bounds how long a piece of work may take.
 *
 * @param work The work.
 * @param milliseconds Its limit.
 * @param late What the error says when the limit passes first.
 * @returns What the work gave.
 * @throws Error with `late` when it did not finish in time; the work's own error otherwise.
 */
export async function within<T>(work: Promise<T>, milliseconds: number, late: string): Promise<T> {
  let timer = 0;
  const limit = new Promise<never>((_, reject) => {
    timer = window.setTimeout(() => {
      reject(new Error(late));
    }, milliseconds);
  });
  try {
    return await Promise.race([work, limit]);
  } finally {
    window.clearTimeout(timer);
  }
}
