/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * EQ, blur, and convolution (13 to 18), on a signal; along a picture's rows and then its columns, the
 * same is done to the picture.
 * @module
 */
import { each, picture, type Picture, type Signal } from './picture';

/** What stands past a signal's ends: nothing, the end held, or the signal over again. */
export type Border = 'zero' | 'clamp' | 'wrap';

/**
 * Reads a signal past its ends.
 *
 * @param signal The signal.
 * @param index The place.
 * @param border What is past the ends.
 * @returns The value.
 */
export function read(signal: Signal, index: number, border: Border): number {
  const { length } = signal;
  const place = border === 'wrap' ? ((index % length) + length) % length : border === 'clamp' ? Math.min(length - 1, Math.max(0, index)) : index;
  return signal[place] ?? 0;
}

/**
 * Leaves a shifted copy of a kernel at every value: a convolution reverb, or a lens's spread of a
 * point.
 *
 * @param signal The signal.
 * @param kernel The response to a single 1. It is not made to sum to 1.
 * @param anchor The kernel's place that stays where the value was: 0 for a reverb, which only looks
 *   back; its middle for a blur.
 * @param border What is past the ends.
 * @returns As many values as came in.
 */
export function convolve(signal: Signal, kernel: Signal, anchor = 0, border: Border = 'zero'): Float64Array {
  return each(signal, (_, index) => {
    let sum = 0;
    for (let tap = 0; tap < kernel.length; tap += 1) {
      sum += (kernel[tap] ?? 0) * read(signal, index + anchor - tap, border);
    }
    return sum;
  });
}

/**
 * The same over a whole picture, with a kernel that is a picture too: a lens's blur, a glow's star.
 *
 * @param from The picture.
 * @param kernel The gray picture one bright pixel becomes, its middle staying in place.
 * @returns The picture, black past its edges.
 */
export function convolvePicture(from: Picture, kernel: Picture): Picture {
  const { width, height, channels, data } = from;
  const [midX, midY] = [kernel.width >> 1, kernel.height >> 1];
  return picture(width, height, channels, (x, y, channel) => {
    let sum = 0;
    for (const [index, weight] of kernel.data.entries()) {
      const fromX = x + midX - (index % kernel.width);
      const fromY = y + midY - Math.floor(index / kernel.width);
      if (fromX >= 0 && fromX < width && fromY >= 0 && fromY < height) {
        sum += weight * (data[(fromY * width + fromX) * channels + channel] ?? 0);
      }
    }
    return sum;
  });
}

/**
 * Averages N values that lie together: a moving average, or one pass of a box blur.
 *
 * @param signal The signal.
 * @param size N.
 * @param causal Whether only values up to each place are averaged, which is `(N - 1) / 2` late.
 * @param border What is past the ends.
 * @returns The averages.
 */
export function boxBlur(signal: Signal, size: number, causal = false, border: Border = 'clamp'): Float64Array {
  return convolve(signal, new Float64Array(size).fill(1 / size), causal ? 0 : size >> 1, border);
}

/**
 * The weights of a Gaussian blur, out to three and a half deviations.
 *
 * @param sigma The standard deviation, in samples or pixels.
 * @returns The weights, which sum to 1, the middle one the largest.
 */
export function gaussian(sigma: number): Float64Array {
  const reach = Math.ceil(3.5 * sigma);
  const weights = Float64Array.from({ length: 2 * reach + 1 }, (_, index) => Math.exp(-((index - reach) ** 2) / (2 * sigma * sigma)));
  const sum = weights.reduce((total, weight) => total + weight, 0);
  return weights.map((weight) => weight / sum);
}

/**
 * Blurs with a Gaussian, which as an EQ is a low-pass without resonance.
 *
 * @param signal The signal.
 * @param sigma The standard deviation, in samples or pixels.
 * @param border What is past the ends.
 * @returns The blurred signal.
 */
export function gaussianBlur(signal: Signal, sigma: number, border: Border = 'clamp'): Float64Array {
  const kernel = gaussian(sigma);
  return convolve(signal, kernel, kernel.length >> 1, border);
}

/**
 * What a Gaussian blur leaves of a frequency.
 *
 * @param sigma The standard deviation, in samples or pixels.
 * @param frequency In cycles a sample or a pixel.
 * @returns The gain.
 */
export function gaussianGain(sigma: number, frequency: number): number {
  return Math.exp(-2 * (Math.PI * sigma * frequency) ** 2);
}

/**
 * Takes each value's predecessor from it, which leaves the changes: a crude high-pass, or an edge
 * filter.
 *
 * @param signal The signal.
 * @returns The differences, positive where it rises; the first is 0.
 */
export function difference(signal: Signal): Float64Array {
  return each(signal, (value, index) => value - (signal[Math.max(0, index - 1)] ?? 0));
}

/**
 * Adds back what a blur takes away, and more: a parallel boost of the highs, or an unsharp mask.
 *
 * @param signal The signal.
 * @param amount How much is added: at 1, what the blur removes whole comes out doubled.
 * @param sigma The blur's standard deviation.
 * @returns The signal, which may pass its own range at an edge.
 */
export function unsharp(signal: Signal, amount: number, sigma: number): Float64Array {
  const soft = gaussianBlur(signal, sigma);
  return each(signal, (value, index) => value + amount * (value - (soft[index] ?? 0)));
}

/**
 * Halves a signal, blurred first.
 *
 * @param signal The signal.
 * @returns Every second value.
 */
function halve(signal: Signal): Float64Array<ArrayBuffer> {
  const soft = gaussianBlur(signal, 1);
  return Float64Array.from({ length: Math.ceil(signal.length / 2) }, (_, index) => soft[2 * index] ?? 0);
}

/**
 * Doubles a signal, in straight lines.
 *
 * @param signal The signal.
 * @param length How many values to make.
 * @returns The values.
 */
function expand(signal: Signal, length: number): Float64Array<ArrayBuffer> {
  return Float64Array.from({ length }, (_, index) => (read(signal, index >> 1, 'clamp') + read(signal, (index + 1) >> 1, 'clamp')) / 2);
}

/**
 * Splits a signal by scale: what each halving loses, finest first, and the coarse rest.
 *
 * @param signal The signal.
 * @param levels How many halvings.
 * @returns One more list than that.
 */
export function pyramid(signal: Signal, levels: number): Float64Array[] {
  const bands: Float64Array[] = [];
  let rest = each(signal, (value) => value);
  for (let level = 0; level < levels; level += 1) {
    const coarse = halve(rest);
    const back = expand(coarse, rest.length);
    bands.push(rest.map((value, index) => value - (back[index] ?? 0)));
    rest = coarse;
  }
  return [...bands, rest];
}

/**
 * Puts a pyramid together again, exactly where no band was changed.
 *
 * @param bands What {@link pyramid} answered, each scaled as wished.
 * @returns The signal.
 */
export function rebuild(bands: readonly Signal[]): Float64Array {
  return bands.slice(0, -1).reduceRight<Float64Array<ArrayBuffer>>(
    (rest, band) => {
      const back = expand(rest, band.length);
      return each(band, (value, index) => value + (back[index] ?? 0));
    },
    each(bands.at(-1) ?? [], (value) => value),
  );
}
