/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The source marks some models write inside their words, taken out of what the page shows.
 *
 * The control plane removes them as a reply streams (`control/citations.py`, the same rules);
 * what a project saved with them still holds them, so the page cleans the agent's words where it
 * reads them. A mark is a run from U+E200 to U+E201 holding a name and parts split by U+E202, the
 * older `【12†source】`, or either name and ids with the private characters lost
 * (`citeturn0search1`). An `entity` mark holds a word of the sentence and a `url` mark a link,
 * which stay; every other mark goes, with the space it would leave doubled or before punctuation.
 * The private form goes wherever it stands; the other two are left alone inside code.
 * @module
 */
import { isString } from './narrow';

/** The private characters no one writes, dropped where one stands alone. */
const STRAY = /[\ue200-\ue206]/g;

/** Anything a mark could be, for a quick look before any work. */
const SUSPECT = /[\ue200-\ue206†]|turn\d/;

/** A mark with its private characters. */
const PRIVATE = '\\ue200[^\\ue200\\ue201\\n]{0,2000}\\ue201';

/** The bracketed mark, and the mark whose private characters are lost. */
const PLAIN =
  '【\\d+(?::\\d+)?†[^【】\\n]{0,200}】|(?<![A-Za-z0-9_/.-])(?:filecite|cite|navlist|video|entity|i)' +
  '(?:turn\\d+(?:search|view|news|image|file|fetch|product|sports|finance|forecast|academia|reddit|video|maps|ref)\\d+)+' +
  '(?:L\\d+(?:-L\\d+)?)?';

/** Fenced blocks and code spans, which the plain forms are left alone in. */
const CODE = /(```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)|`[^`\n]*`)/;

/** What a space left by a removed mark may not stand before. */
const AFTER_SPACE = /^[\n.,;:!?)\]}。，、！？；：）】»”’؟،؛]/;

/**
 * The words a private mark leaves behind.
 *
 * @param mark The whole mark.
 * @returns An `entity`'s name, a `url`'s link, or nothing.
 */
function named(mark: string): string {
  const [name, first = '', second = ''] = mark.slice(1, -1).split('\ue202');
  if (name === 'entity') {
    try {
      const parts: unknown = JSON.parse(first);
      const word: unknown = Array.isArray(parts) ? parts[1] : undefined;
      return isString(word) ? word : '';
    } catch {
      return '';
    }
  }
  if (name === 'url') {
    return /^https?:\/\/[^\s()]+$/.test(second) ? `[${first || second}](${second})` : first;
  }
  return '';
}

/**
 * Takes the runs of marks of one form out of a text, settling the spaces around each run.
 *
 * @param text The text.
 * @param form The source of a pattern that matches one mark.
 * @returns The text without them.
 */
function without(text: string, form: string): string {
  const one = new RegExp(form, 'g');
  const run = new RegExp(`([ \\t]*)((?:(?:${form})[ \\t]*)+)`, 'g');
  return text.replace(run, (match: string, before: string, marks: string, ...rest: unknown[]) => {
    const offset = rest.find((value) => typeof value === 'number') ?? 0;
    const after = /[ \t]*$/.exec(marks)?.[0] ?? '';
    const words = (marks.match(one) ?? []).map((mark) => (mark.startsWith('\ue200') ? named(mark) : '')).join('');
    if (words !== '') {
      return before + words + after;
    }
    const next = text.slice(offset + match.length);
    if (next === '' || AFTER_SPACE.test(next)) {
      return '';
    }
    const start = offset === 0 || text.charAt(offset - 1) === '\n';
    return start ? '' : before || after;
  });
}

/**
 * A text without its source marks.
 *
 * @param text What a model wrote.
 * @returns The same text, unchanged where it holds no mark.
 */
export function withoutCitations(text: string): string {
  if (!SUSPECT.test(text)) {
    return text;
  }
  return without(text, PRIVATE)
    .split(CODE)
    .map((piece, place) => (place % 2 === 0 ? without(piece, PLAIN) : piece))
    .join('')
    .replace(STRAY, '');
}

/**
 * A value of a wire message with every text in it cleaned ({@link withoutCitations}).
 *
 * @param value Any parsed JSON value.
 * @returns A value of the same shape.
 */
export function cleanedValue(value: unknown): unknown {
  if (isString(value)) {
    return withoutCitations(value);
  }
  if (Array.isArray(value)) {
    return value.map(cleanedValue);
  }
  if (typeof value === 'object' && value !== null) {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, cleanedValue(item)]));
  }
  return value;
}

/**
 * A wire message's record with every text in it cleaned ({@link cleanedValue}).
 *
 * @param record The record.
 * @returns A record with the same keys.
 */
export function cleanedRecord(record: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(Object.entries(record).map(([key, item]) => [key, cleanedValue(item)]));
}
