/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The spoken words: the recording's times, under the script's own words.
 *
 * The voice is one take, transcribed to `{"words": [{"text", "start", "end", "type"}]}`, `w` also
 * being taken for `text`. The transcriber's spelling is not the script's, so only the times are
 * used: the script's words take them one for one. Spacing entries, `audio_event` noises, and words
 * written in brackets take no part.
 * @module
 */

/** The span of one spoken word, in seconds of the take. */
export interface Span {
  /** When it starts. */
  start: number;
  /** When it ends. */
  end: number;
}

/** The spoken words of a take, in order. */
export type Timings = readonly Span[];

/** The fields of a value that is an object, else none. */
function fieldsOf(value: unknown): Map<string, unknown> {
  return new Map(typeof value === 'object' && value !== null ? Object.entries(value) : []);
}

/**
 * The timings of a parsed transcript.
 *
 * @throws Where a spoken word has no start or end.
 */
export function timingsOf(parsed: unknown): Timings {
  const words: unknown = fieldsOf(parsed).get('words');
  return (Array.isArray(words) ? words : []).flatMap((word: unknown) => {
    const fields = fieldsOf(word);
    const text = fields.get('text') ?? fields.get('w');
    const type = fields.get('type');
    if ((type !== undefined && type !== 'word') || (typeof text === 'string' && text.startsWith('['))) {
      return [];
    }
    const span = { start: Number(fields.get('start')), end: Number(fields.get('end')) };
    if (!Number.isFinite(span.start) || !Number.isFinite(span.end)) {
      throw new Error(`A spoken word needs a start and an end: ${JSON.stringify(word)}`);
    }
    return [span];
  });
}

/**
 * The script's words, each with its time in the take and the line of the script it is in.
 *
 * @throws Where the take does not have as many words as the script.
 */
export function align(timings: Timings, lines: readonly string[]): (Span & { text: string; line: number })[] {
  const words = lines.flatMap((text, line) => text.split(' ').map((word) => ({ text: word, line })));
  if (words.length !== timings.length) {
    throw new Error(`The script has ${String(words.length)} words and the take ${String(timings.length)}.`);
  }
  return words.map((word, index) => ({ ...word, ...(timings[index] ?? { start: 0, end: 0 }) }));
}
