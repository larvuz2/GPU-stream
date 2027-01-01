/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Small pieces of sound written as data, which the analyzers of both languages render and read.
 *
 * A recipe (`recipes.json`) is a length, a sample rate, and voices; rendering adds the voices up in
 * 64-bit floats, in the order written, with no clipping. Every voice has `gain` (1 when left out)
 * and `pan` (`[left, right]`, `[1, 1]` when left out), and sounds once at each second of `at`, from
 * sample `floor(at * rate + 0.5)` on, `t` being the seconds since that sample, for `length` seconds
 * (`floor(length * rate + 0.5)` samples). With `every` and `until` in place of `at` it sounds at
 * `from + k * every` for every whole `k` from 0 while that is below `until`.
 *
 * | `kind` | `length` | the sample at `t` |
 * |---|---|---|
 * | `click` | 0.02 | `cos(2 pi 2000 t) * exp(-t / 0.002)` |
 * | `kick` | 1 | `sin(2 pi (45 t + 3.6 (1 - exp(-t / 0.03)))) * exp(-t / 0.12)` |
 * | `snare` | 0.6 | `0.5 sin(2 pi 190 t) * exp(-t / 0.06) + 0.5 r * exp(-t / 0.08)` |
 * | `hat` | 0.25 | `0.5 (r - previous r) * exp(-t / 0.03)`, the `r` before the first being 0 |
 * | `tone` | its own | `sin(2 pi hz t) * swell` |
 * | `noise` | its own | `r * swell` |
 *
 * `r` is white noise from -1 to 1: `s = (s * 1664525 + 1013904223) mod 2^32`, then `r = s / 2^31 - 1`,
 * with `s` starting at the voice's `seed` (1 when left out) at each sound, one step a sample.
 * `swell` is `min(1, t / rise, (length - t) / rise)`, or 1 where `rise` is 0 or left out.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import recipes from './recipes.json';

/** One voice of a recipe, with everything it may leave out filled in. */
interface Voice {
  readonly kind: string;
  readonly at: readonly number[];
  readonly gain: number;
  readonly pan: readonly [number, number];
  readonly hz: number;
  readonly length: number;
  readonly rise: number;
  readonly seed: number;
}

/** A rendered recipe. */
export interface Rendered {
  /** The left and the right channel. */
  readonly channels: readonly [Float64Array, Float64Array];
  readonly sampleRate: number;
  readonly seconds: number;
}

/** How long the struck voices sound, in seconds. */
const LENGTHS: Readonly<Record<string, number>> = { click: 0.02, kick: 1, snare: 0.6, hat: 0.25 };

/** The names of the recipes. */
export const RECIPE_NAMES: readonly string[] = Object.keys(recipes);

/**
 * Reads one voice.
 *
 * @param value The voice as written.
 * @returns It, with its defaults.
 * @throws {Error} Where it has no kind.
 */
function readVoice(value: unknown): Voice {
  if (!isRecord(value) || !isString(value.kind)) {
    throw new Error('A voice has no kind.');
  }
  const read = (key: string, missing: number): number => (isNumber(value[key]) ? value[key] : missing);
  const at: number[] = [];
  if (isNumber(value.every)) {
    for (let index = 0; read('from', 0) + index * value.every < read('until', 0); index += 1) {
      at.push(read('from', 0) + index * value.every);
    }
  } else if (Array.isArray(value.at)) {
    at.push(...value.at.filter(isNumber));
  }
  const pan: readonly unknown[] = Array.isArray(value.pan) ? value.pan : [];
  const left = pan[0];
  const right = pan[1];
  return {
    kind: value.kind,
    at,
    gain: read('gain', 1),
    pan: [isNumber(left) ? left : 1, isNumber(right) ? right : 1],
    hz: read('hz', 440),
    length: read('length', LENGTHS[value.kind] ?? 1),
    rise: read('rise', 0),
    seed: read('seed', 1),
  };
}

/**
 * One sample of a voice.
 *
 * @param voice The voice.
 * @param t The seconds since it was struck.
 * @param r The noise at this sample.
 * @param before The noise at the sample before.
 * @returns The sample, before its gain.
 */
function sound(voice: Voice, t: number, r: number, before: number): number {
  const turn = 2 * Math.PI;
  const swell = voice.rise > 0 ? Math.min(1, t / voice.rise, (voice.length - t) / voice.rise) : 1;
  switch (voice.kind) {
    case 'click':
      return Math.cos(turn * 2000 * t) * Math.exp(-t / 0.002);
    case 'kick':
      return Math.sin(turn * (45 * t + 3.6 * (1 - Math.exp(-t / 0.03)))) * Math.exp(-t / 0.12);
    case 'snare':
      return 0.5 * Math.sin(turn * 190 * t) * Math.exp(-t / 0.06) + 0.5 * r * Math.exp(-t / 0.08);
    case 'hat':
      return 0.5 * (r - before) * Math.exp(-t / 0.03);
    case 'tone':
      return Math.sin(turn * voice.hz * t) * swell;
    default:
      return r * swell;
  }
}

/**
 * Renders a recipe.
 *
 * @param value A recipe, or the name of one in `recipes.json`.
 * @returns Its two channels.
 * @throws {Error} Where there is no such recipe, or it is not of that shape.
 */
export function render(value: unknown): Rendered {
  const found: unknown = isString(value) ? new Map<string, unknown>(Object.entries(recipes)).get(value) : value;
  if (!isRecord(found) || !isNumber(found.seconds) || !Array.isArray(found.voices)) {
    throw new Error(`There is no recipe ${String(value)}.`);
  }
  const sampleRate = isNumber(found.rate) ? found.rate : 48000;
  const total = Math.floor(found.seconds * sampleRate + 0.5);
  const left = new Float64Array(total);
  const right = new Float64Array(total);
  for (const voice of found.voices.map(readVoice)) {
    for (const at of voice.at) {
      const start = Math.floor(at * sampleRate + 0.5);
      const count = Math.floor(voice.length * sampleRate + 0.5);
      let state = voice.seed;
      let before = 0;
      for (let index = 0; index < count && start + index < total; index += 1) {
        state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
        const r = state / 2 ** 31 - 1;
        const sample = voice.gain * sound(voice, index / sampleRate, r, before);
        before = r;
        left[start + index] = (left[start + index] ?? 0) + sample * voice.pan[0];
        right[start + index] = (right[start + index] ?? 0) + sample * voice.pan[1];
      }
    }
  }
  return { channels: [left, right], sampleRate, seconds: total / sampleRate };
}
