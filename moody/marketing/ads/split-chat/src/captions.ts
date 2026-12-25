/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The captions of the spoken words: one to four words at a time, cut at the ends of phrases, the
 * word being said lit in lime. A group shows from its first word until the next group, or a
 * moment past its last word where nothing follows.
 * @module
 */
import type { Word } from '../config.ts';

/** Words shown together. */
export interface Group {
  /** The words. */
  words: readonly Word[];
  /** When they show. */
  from: number;
  /** When they go. */
  to: number;
}

/** The longest a group is, in words and in characters, and the pause that ends one. */
const LIMIT = { words: 4, characters: 17, pause: 0.3, linger: 0.45 };

/** Cuts the words into groups. */
export function groupsOf(words: readonly Word[]): Group[] {
  const groups: Word[][] = [];
  let group: Word[] = [];
  for (const word of words) {
    const last = group.at(-1);
    const length = group.reduce((sum, one) => sum + one.text.length + 1, word.text.length);
    if (
      last !== undefined &&
      (group.length >= LIMIT.words || word.line !== last.line || length > LIMIT.characters || word.start - last.end > LIMIT.pause || /[.?!,…]$/.test(last.text))
    ) {
      groups.push(group);
      group = [];
    }
    group.push(word);
  }
  if (group.length > 0) {
    groups.push(group);
  }
  return groups.map((one, index) => {
    const from = one[0]?.start ?? 0;
    const end = (one.at(-1)?.end ?? from) + LIMIT.linger;
    return { words: one, from, to: Math.min(end, groups[index + 1]?.[0]?.start ?? end) };
  });
}
