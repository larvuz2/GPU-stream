/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What is painted on the field, as the program lists it.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';

/** How many rows a stroke of the usual brush covers. */
export const STROKE_ROWS = 2;

/** A stroke of the piece: its rows and its time. */
export interface Taken {
  row: number;
  rows: number;
  startSec: number;
  endSec: number;
}

/** A stroke as the program lists it. */
export interface Painted extends Taken {
  strokeId: string;
  soundId: number | null;
  name: string;
  muted: boolean;
  /** The most treble its place leaves it, in hertz, or `null` in front, where it keeps all. */
  topHz: number | null;
  fadeInSec: number;
  fadeOutSec: number;
}

/**
 * Reads the program's list of strokes.
 *
 * @param listed What `list_strokes` answered.
 * @returns The strokes.
 */
export function paintedOf(listed: unknown): Painted[] {
  const strokes: unknown[] = isRecord(listed) && Array.isArray(listed.strokes) ? listed.strokes : [];
  return strokes.flatMap((stroke) => {
    if (!isRecord(stroke) || !isNumber(stroke.startSec) || !isNumber(stroke.endSec) || !isNumber(stroke.row)) {
      return [];
    }
    const place = isRecord(stroke.place) ? stroke.place : {};
    return [
      {
        row: stroke.row,
        rows: isNumber(stroke.rows) ? stroke.rows : STROKE_ROWS,
        startSec: stroke.startSec,
        endSec: stroke.endSec,
        soundId: isNumber(stroke.soundId) ? stroke.soundId : null,
        name: isString(stroke.name) ? stroke.name : '',
        muted: stroke.muted === true,
        topHz: isNumber(place.lowpassHz) ? place.lowpassHz : null,
        strokeId: isString(stroke.strokeId) ? stroke.strokeId : '',
        fadeInSec: isNumber(stroke.fadeInSec) ? stroke.fadeInSec : 0,
        fadeOutSec: isNumber(stroke.fadeOutSec) ? stroke.fadeOutSec : 0,
      },
    ];
  });
}
