/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the composer's Blood toggle writes into a message.
 *
 * Blood is used where the person asks for it by name and nowhere else (the `blood` skill), so the
 * toggle sends nothing of its own on the wire and stores nothing: it adds one plain line to the
 * message, which the person reads in their own words. A message that already names the language is
 * left as it is. The word alone is no such name, since it is also an ordinary one (a blood moon, a
 * wall written in blood), and a line added twice costs nothing where a line left out loses the
 * request, so only unmistakable wordings count.
 * @module
 */

/** The line the toggle adds. */
export const BLOOD_LINE = 'Use Blood to build this.';

/** Wordings that name the language: "Blood language", and, capitalized, "use", "using", "in", or "with Blood". */
const NAMED: readonly RegExp[] = [/\bblood[\s-]+lang(uage)?\b/i, /\b([Uu]se|[Uu]sing|[Ii]n|[Ww]ith)\s+(the\s+)?Blood\b(?![-’'])(?!\s+[A-Z])/];

/**
 * Says whether words already ask for the Blood language.
 *
 * @param words A message.
 * @returns Whether they name it.
 */
export function namesBlood(words: string): boolean {
  return NAMED.some((wording) => wording.test(words));
}

/**
 * Writes a message with the request for Blood as its last line.
 *
 * @param words The message, which may be empty where it is files alone.
 * @returns The message, unchanged where it already names Blood.
 */
export function withBlood(words: string): string {
  if (namesBlood(words)) {
    return words;
  }
  const written = words.trimEnd();
  return written === '' ? BLOOD_LINE : `${written}\n${BLOOD_LINE}`;
}
