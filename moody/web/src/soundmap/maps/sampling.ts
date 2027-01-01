/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Sampling and resolution (1 to 6): where a signal is read, and how many values it may take.
 * @module
 */
import { each, noise, picture, type Picture, type Signal } from './picture';

/**
 * Keeps every Mth value and filters nothing, as a bitcrusher's rate reduction does, or a picture
 * scaled by nearest neighbor.
 *
 * @param signal The signal.
 * @param every M.
 * @returns The values kept.
 */
export function decimate(signal: Signal, every: number): Float64Array {
  return Float64Array.from({ length: Math.ceil(signal.length / every) }, (_, index) => signal[index * every] ?? 0);
}

/**
 * Where a frequency lands once it is sampled too slowly for it.
 *
 * @param frequency The frequency, in hertz or in cycles a pixel.
 * @param rate The samples a second, or 1 a pixel.
 * @returns Its alias, from 0 to half the rate.
 */
export function folded(frequency: number, rate: number): number {
  const within = Math.abs(frequency) % rate;
  return Math.min(within, rate - within);
}

/**
 * Changes the number of samples with a filter for the coarser of the two grids: a windowed sinc, its
 * ends held, the samples' centers aligned.
 *
 * @param signal The signal.
 * @param length How many samples to make.
 * @param lobes The sinc's lobes on each side.
 * @returns The samples.
 */
export function resample(signal: Signal, length: number, lobes = 8): Float64Array {
  const ratio = signal.length / length;
  const wide = Math.max(1, ratio);
  return Float64Array.from({ length }, (_, index) => {
    const center = (index + 0.5) * ratio - 0.5;
    let [sum, weights] = [0, 0];
    for (let at = Math.ceil(center - lobes * wide); at <= center + lobes * wide; at += 1) {
      const x = (at - center) / wide;
      const weight = x === 0 ? 1 : (Math.sin(Math.PI * x) / (Math.PI * x)) * Math.cos((Math.PI * x) / (2 * lobes)) ** 2;
      sum += weight * (signal[Math.min(signal.length - 1, Math.max(0, at))] ?? 0);
      weights += weight;
    }
    return sum / weights;
  });
}

/**
 * Repeats each value over M places: a sample and hold, or a film played on fewer frames.
 *
 * @param signal The signal.
 * @param every M.
 * @returns As many values as came in.
 */
export function hold(signal: Signal, every: number): Float64Array {
  return each(signal, (_, index) => signal[every * Math.floor(index / every)] ?? 0);
}

/**
 * The moment a film on fewer frames shows: the same hold, on time itself.
 *
 * @param second The moment.
 * @param fps The frames a second it is held to.
 * @returns The moment of the frame that is held.
 */
export function heldTime(second: number, fps: number): number {
  return Math.floor(second * fps + 1e-9) / fps;
}

/**
 * Bends a signal on a finer grid, so that the harmonics it makes do not fold back: up, through the
 * function, filtered, and down.
 *
 * @param signal The signal.
 * @param bend The function of one value.
 * @param factor How many times finer the grid is.
 * @returns As many values as came in.
 */
export function oversample(signal: Signal, bend: (value: number) => number, factor = 4): Float64Array {
  return resample(each(resample(signal, signal.length * factor), bend), signal.length);
}

/**
 * Draws a shader on a finer grid and averages each pixel's square of it.
 *
 * @param width Pixels across.
 * @param height Pixels down.
 * @param shade The value at a place, in pixels.
 * @param factor Places a pixel is read at, along each side.
 * @returns The picture, gray.
 */
export function supersample(width: number, height: number, shade: (x: number, y: number) => number, factor = 4): Picture {
  return picture(width, height, 1, (x, y) => {
    let sum = 0;
    for (let index = 0; index < factor * factor; index += 1) {
      sum += shade(x + ((index % factor) + 0.5) / factor, y + (Math.floor(index / factor) + 0.5) / factor);
    }
    return sum / (factor * factor);
  });
}

/**
 * Rounds to one of the values that so many bits hold.
 *
 * @param value From 0 to 1: of a signal from -1 to 1, half of it and a half.
 * @param bits The bits.
 * @returns The nearest of `2 ** bits` even steps from 0 to 1.
 */
export function quantize(value: number, bits: number): number {
  const steps = 2 ** bits - 1;
  return Math.round(steps * value) / steps;
}

/** The thresholds of a 4 by 4 ordered dither, 0 to 15. */
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5] as const;

/**
 * Rounds to fewer bits with a small signal added first, which trades bands for an even grain.
 *
 * @param signal Values from 0 to 1.
 * @param bits The bits.
 * @param kind `triangular` noise, as in a sound's export; `ordered`, a fixed 4 by 4 pattern; or
 *   `diffusion`, which carries each value's error to the next.
 * @param row The row the signal is, for the ordered pattern.
 * @param seed The noise's seed.
 * @returns The values, each of `2 ** bits` steps.
 */
export function dither(signal: Signal, bits: number, kind: 'triangular' | 'ordered' | 'diffusion' = 'triangular', row = 0, seed = 1): Float64Array {
  const step = 1 / (2 ** bits - 1);
  const next = noise(seed + row * 7919);
  let error = 0;
  return each(signal, (value, index) => {
    if (kind === 'diffusion') {
      const wanted = value + error;
      const given = Math.min(1, Math.max(0, quantize(wanted, bits)));
      error = wanted - given;
      return given;
    }
    const added = kind === 'triangular' ? next() - next() : ((BAYER[(row % 4) * 4 + (index % 4)] ?? 0) + 0.5) / 16 - 0.5;
    return Math.min(1, Math.max(0, quantize(value + added * step, bits)));
  });
}
