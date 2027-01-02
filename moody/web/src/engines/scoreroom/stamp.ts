/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the page keeps in the program's saved project: which film the piece is for, how loud the
 * film's own sound plays under it, what its finished sound is held to, and what each part of the page
 * has.
 *
 * The program's project file is a ZIP archive, and what it has no place for goes in the archive's
 * comment, which every reader of the format skips. It is saved, restored, and copied with the
 * piece itself, so it needs no second file, no field of the studio's manifest, and no storage of
 * the browser, which every project of the site would share.
 * @module
 */
import { isNumber, isRecord, isString, nullable } from '../../lib/narrow';

/** What the page keeps with the piece. */
export interface Stamp {
  /** The film's name in the app's `/files/`, or `null` for none. */
  film: string | null;
  /** The level of the film's own sound, 0 to 1. */
  level: number;
  /** The highest true peak its finished sound has, in dB; a piece saved without one comes as it is mixed. */
  truePeak?: number | undefined;
  /** What each part of the page (`part.ts`) keeps, by its name; each reads its own. */
  parts?: Record<string, unknown> | undefined;
}

/** What marks the comment as the page's. */
const MARK = 'scoreroom:';

/** The signature of a ZIP's end record, whose 22 fixed bytes the comment follows. */
const END_SIGNATURE = 0x06054b50;
const END_BYTES = 22;
const COMMENT_LIMIT = 0xffff;

/**
 * Finds a ZIP's end record.
 *
 * @param bytes The archive.
 * @returns Where it starts, or `null` where the bytes are no archive.
 */
function endOf(bytes: Uint8Array): number | null {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  for (let at = bytes.byteLength - END_BYTES; at >= Math.max(0, bytes.byteLength - END_BYTES - COMMENT_LIMIT); at -= 1) {
    if (view.getUint32(at, true) === END_SIGNATURE && at + END_BYTES + view.getUint16(at + 20, true) === bytes.byteLength) {
      return at;
    }
  }
  return null;
}

/**
 * Writes the page's note into a saved project.
 *
 * @param project The program's file.
 * @param stamp The note.
 * @returns A copy with the note as the archive's comment; the file as it was where it is no archive.
 */
export function stamped(project: Uint8Array, stamp: Stamp): Uint8Array<ArrayBuffer> {
  const at = endOf(project);
  const note = new TextEncoder().encode(`${MARK}${JSON.stringify(stamp)}`);
  if (at === null || note.byteLength > COMMENT_LIMIT) {
    return new Uint8Array(project);
  }
  const out = new Uint8Array(at + END_BYTES + note.byteLength);
  out.set(project.subarray(0, at + END_BYTES));
  out.set(note, at + END_BYTES);
  new DataView(out.buffer).setUint16(at + 20, note.byteLength, true);
  return out;
}

/**
 * Reads the page's note from a saved project.
 *
 * @param project The file.
 * @returns The note, or `null` where it holds none.
 */
export function stampOf(project: Uint8Array): Stamp | null {
  const at = endOf(project);
  if (at === null) {
    return null;
  }
  const text = new TextDecoder().decode(project.subarray(at + END_BYTES));
  if (!text.startsWith(MARK)) {
    return null;
  }
  try {
    const value: unknown = JSON.parse(text.slice(MARK.length));
    return isRecord(value) && nullable(isString)(value.film) && isNumber(value.level)
      ? { film: value.film, level: Math.min(1, Math.max(0, value.level)), ...(isNumber(value.truePeak) ? { truePeak: value.truePeak } : {}), ...(isRecord(value.parts) ? { parts: value.parts } : {}) }
      : null;
  } catch {
    return null;
  }
}
