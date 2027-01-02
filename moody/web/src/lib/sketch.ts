/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A sketch: what the maker scribbles while listening, shown until the work itself comes.
 *
 * It is drawn for a visitor with no account yet, beside their first reply, and stays in the project
 * that reply becomes once they have one. The reply's stream carries it in states that share an `id`,
 * and the project's log holds the same as events: `drawing` as soon as there is something to draw,
 * `ready` with the picture, or `gone` where there will be none. The newest of an `id` is the one shown, at the place of the
 * first. A sketch is never a result, a library entry, or a file of the project.
 * @module
 */
import { isRecord, isString } from './narrow';

/** How far along a sketch is. */
export type SketchState = 'drawing' | 'ready' | 'gone';

/** One sketch as the control plane reports it. */
export interface Sketch {
  /** What its events share. */
  id: string;
  /** How far along it is. */
  state: SketchState;
  /** A few words of what is drawn, in the person's language; may be empty once gone. */
  caption: string;
  /** The picture's width in pixels, which with the height gives the frame its shape. */
  width: number;
  /** The picture's height in pixels. */
  height: number;
  /** The picture, for a `ready` sketch alone: an `https` address, or the bytes themselves for a signed-out visitor. */
  url?: string;
}

/** The longest caption shown; the control plane writes at most 80 characters. */
const CAPTION_CHARACTERS = 80;

/** The smallest and largest sides a picture is taken to have. */
const SIDES = { least: 16, most: 8192 } as const;

/**
 * Whether a value is the length of a picture's side.
 *
 * @param value The value.
 * @returns `true` for a whole number in {@link SIDES}.
 */
function isSide(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= SIDES.least && value <= SIDES.most;
}

/**
 * Whether an address is an `https` one.
 *
 * @param value The value.
 * @returns `true` for an absolute `https` address.
 */
function isHttps(value: unknown): value is string {
  return isString(value) && URL.canParse(value) && new URL(value).protocol === 'https:';
}

/** A picture carried as its own address: base64 of one of the raster kinds. */
const INLINE_PICTURE = /^data:image\/(?:jpeg|png|webp);base64,[A-Za-z0-9+/]+={0,2}$/;

/**
 * Reads a sketch off the wire.
 *
 * @param value The parsed object.
 * @param from `visitor` for a signed-out visitor's reply, whose picture has no project to be kept
 *   in and so comes as a `data:` address; a project's log carries `https` alone.
 * @returns The sketch, or `null` for an unknown state, a `ready` one without such a picture, or
 *   anything else that is no sketch.
 */
export function readSketch(value: unknown, from: 'project' | 'visitor' = 'project'): Sketch | null {
  if (!isRecord(value)) {
    return null;
  }
  const { id, state, caption, width, height, url } = value;
  if (
    !isString(id) ||
    id === '' ||
    id.length > 100 ||
    !(state === 'drawing' || state === 'ready' || state === 'gone') ||
    !isString(caption) ||
    !isSide(width) ||
    !isSide(height)
  ) {
    return null;
  }
  const sketch: Sketch = { id, state, caption: Array.from(caption).slice(0, CAPTION_CHARACTERS).join(''), width, height };
  if (state !== 'ready') {
    return sketch;
  }
  if (isHttps(url) || (from === 'visitor' && isString(url) && INLINE_PICTURE.test(url))) {
    return { ...sketch, url };
  }
  return null;
}
