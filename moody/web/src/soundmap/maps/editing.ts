/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Editing, speed, and exposure time (43 to 48): which moment of a source is read at each moment of
 * what comes out.
 * @module
 */
import { each, type Signal } from './picture';

/**
 * Reads a signal between its values, in a straight line.
 *
 * @param signal The signal.
 * @param place Where, in values; past the ends they are held.
 * @returns The value.
 */
export function readAt(signal: Signal, place: number): number {
  const held = Math.min(signal.length - 1, Math.max(0, place));
  const index = Math.floor(held);
  const here = signal[index] ?? 0;
  return here + ((signal[index + 1] ?? here) - here) * (held - index);
}

/**
 * Plays a signal at another speed, its pitch with it.
 *
 * @param signal The signal.
 * @param speed 2 for twice as fast, which halves its length and doubles its frequencies.
 * @returns The signal.
 */
export function varispeed(signal: Signal, speed: number): Float64Array {
  return Float64Array.from({ length: Math.round(signal.length / speed) }, (_, index) => readAt(signal, index * speed));
}

/** A moment of what comes out, and the moment of the source that stands there. */
export type Anchor = readonly [out: number, source: number];

/**
 * The moment of the source at a moment of the edit, in straight lines between anchors.
 *
 * @param second The edit's moment.
 * @param anchors Two or more, in order.
 * @returns The source's moment; the first and the last speed go on past the ends.
 */
export function warpTime(second: number, anchors: readonly Anchor[]): number {
  const after = anchors.findIndex(([out]) => out > second);
  const next = after === -1 ? anchors.length - 1 : Math.max(1, after);
  const [fromOut, fromSource] = anchors[next - 1] ?? [0, 0];
  const [toOut, toSource] = anchors[next] ?? [1, 1];
  return fromSource + ((second - fromOut) * (toSource - fromSource)) / (toOut - fromOut);
}

/**
 * Turns a signal, or a run of frames, back to front.
 *
 * @param list The values or the frames.
 * @returns Them, the last first.
 */
export function reverse<Value>(list: ArrayLike<Value>): Value[] {
  return Array.from(list).reverse();
}

/**
 * Makes a sound longer or shorter and keeps its pitch: windows of it are laid down at another
 * spacing, each moved a little to where it continues the last.
 *
 * @param signal The sound.
 * @param factor 2 for twice as long.
 * @param window The window's length, in samples: two or more periods of the lowest tone.
 * @returns The sound. An attack may be heard twice, or smeared.
 */
export function stretch(signal: Signal, factor: number, window = 1024): Float64Array {
  const hop = window >> 1;
  const out = new Float64Array(Math.round(signal.length * factor));
  let last = 0;
  for (let at = 0; at < out.length; at += hop) {
    const wanted = Math.round(at / factor);
    let best = wanted;
    if (at > 0) {
      let most = -Infinity;
      for (let move = -hop / 2; move <= hop / 2; move += 1) {
        let match = 0;
        for (let index = 0; index < hop; index += 4) {
          match += (signal[last + hop + index] ?? 0) * (signal[wanted + move + index] ?? 0);
        }
        if (match > most) {
          most = match;
          best = wanted + move;
        }
      }
    }
    for (let index = 0; index < window && at + index < out.length; index += 1) {
      const taper = at === 0 && index < hop ? 1 : 0.5 - 0.5 * Math.cos((2 * Math.PI * index) / window);
      out[at + index] = (out[at + index] ?? 0) + taper * (signal[best + index] ?? 0);
    }
    last = best;
  }
  return out;
}

/**
 * How long a shutter is open for each frame.
 *
 * @param fps Frames a second.
 * @param angle The shutter's angle, in degrees: 180 is open half the time.
 * @returns The seconds.
 */
export function shutterSeconds(fps: number, angle = 180): number {
  return angle / (360 * fps);
}

/**
 * Averages a source over an open shutter: motion blur, and a short box filter of a sound.
 *
 * @param read The source at a moment, in linear values.
 * @param second When the shutter opens.
 * @param open How long it is open, in seconds.
 * @param count How many moments are read, evenly.
 * @returns The average.
 */
export function shutter(read: (second: number) => number, second: number, open: number, count = 16): number {
  let sum = 0;
  for (let index = 0; index < count; index += 1) {
    sum += read(second + ((index + 0.5) * open) / count);
  }
  return sum / count;
}

/**
 * Keeps a sound going from one short stretch of it, which a held frame does for a picture.
 *
 * @param signal The sound.
 * @param start Where the stretch starts.
 * @param length How long it is, in samples: one sample alone would be silence.
 * @param total How many samples to make.
 * @returns The stretch over and over, each pass faded into the next over a quarter of it.
 */
export function freeze(signal: Signal, start: number, length: number, total: number): Float64Array {
  const fade = length >> 2;
  const step = length - fade;
  return each(new Float64Array(total), (_, index) => {
    const into = index % step;
    const here = signal[start + into] ?? 0;
    // The end of the last pass lies under the beginning of this one.
    return into < fade && index >= step ? (here * into + (signal[start + step + into] ?? 0) * (fade - into)) / fade : here;
  });
}

/**
 * The moment a film shows that stands still for a while and then goes on from there.
 *
 * @param second The moment.
 * @param from When it stops.
 * @param length How long it stands.
 * @returns The film's own moment.
 */
export function freezeTime(second: number, from: number, length: number): number {
  return second < from ? second : Math.max(from, second - length);
}
