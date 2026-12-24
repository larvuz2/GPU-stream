/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a sound a card carries is called once it is saved.
 *
 * A card's file goes by the short name its components use (`mix`, `take-2`), and its address ends in
 * the name it was kept under, behind a random start. Neither is what a person looks for among their
 * downloads, so a file is saved under the words the card shows for it, with the ending its address
 * carries: `Slow harbor pad.m4a`.
 * @module
 */

/** The longest name a file is given, without its ending; some file systems refuse much more. */
const MAX_NAME = 100;

/**
 * Reads what kind of file an address leads to.
 *
 * @param url The address. One the page holds itself (`blob:`) has no path, so it may name its file
 *   after a `#`.
 * @returns The ending without its dot, lowercase, or an empty string where the address has none.
 */
export function endingOf(url: string): string {
  const address = new URL(url, 'https://moody.invalid/');
  const path = address.protocol === 'blob:' ? address.hash : address.pathname;
  return /\.([a-z0-9]{1,8})$/i.exec(path)?.[1]?.toLowerCase() ?? '';
}

/**
 * Names a file to save.
 *
 * @param words What the person knows it by.
 * @param url Its address, for its ending.
 * @returns The words as a file name every system takes, with the ending.
 */
export function savedName(words: string, url: string): string {
  const ending = endingOf(url);
  const said = ending !== '' && words.toLowerCase().endsWith(`.${ending}`) ? words.slice(0, -ending.length - 1) : words;
  const plain = said
    .replace(/[\\/:*?"<>|\p{Cc}]+/gu, ' ')
    .replace(/\s+/g, ' ')
    .replace(/^[\s.]+|[\s.]+$/g, '')
    .slice(0, MAX_NAME)
    .trimEnd();
  const name = plain === '' ? 'Sound' : plain;
  return ending === '' ? name : `${name}.${ending}`;
}
