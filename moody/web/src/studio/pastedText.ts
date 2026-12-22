/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Whether a paste into the message box stays in it or is attached as a text file.
 *
 * A paste longer than {@link PASTE_AS_FILE_AFTER} characters is attached to the message as a plain
 * text file, a chip above the box like any other attachment, rather than landing in the box: a long
 * run of references or notes buries what the person is writing around it, and as a file the agent
 * reads it whole. A shorter paste goes into the box as it always has, and typing never becomes a
 * file however long it grows. The first such file of a message is `pasted-text.txt`, and each
 * further one takes the next free number (`pasted-text-2.txt`, `pasted-text-3.txt`), so every chip,
 * and every entry in the library, can be told apart.
 *
 * This module decides only; the composer reads the paste and attaches the file (`Composer.tsx`).
 * @module
 */

/**
 * The longest paste that stays in the message box, in characters as the box counts them (UTF-16
 * code units, as a text field's `maxLength` does).
 */
export const PASTE_AS_FILE_AFTER = 4_000;

/** The content type of a pasted text's file. */
export const PASTED_TEXT_TYPE = 'text/plain;charset=utf-8';

/**
 * The name of the n-th pasted text's file of a message.
 *
 * @param n Its number, from 1.
 * @returns `pasted-text.txt` for the first, `pasted-text-<n>.txt` after it.
 */
function nameOf(n: number): string {
  return n === 1 ? 'pasted-text.txt' : `pasted-text-${String(n)}.txt`;
}

/**
 * Decides what a paste of text becomes.
 *
 * @param text The text pasted.
 * @param taken The names of the files already attached to the message.
 * @returns `null` where the paste stays in the box, else the name its file is attached under: the
 *   first of `pasted-text.txt`, `pasted-text-2.txt`, and so on that no attached file has.
 */
export function pastedTextFile(text: string, taken: readonly string[]): string | null {
  if (text.length <= PASTE_AS_FILE_AFTER) {
    return null;
  }
  let n = 1;
  while (taken.includes(nameOf(n))) {
    n += 1;
  }
  return nameOf(n);
}
