/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Spectrum, phase, and restoration (19 to 24). A spectrum here is of a signal taken to repeat, whose
 * length is a power of two.
 * @module
 */
import { Fft } from '../fft';
import { read } from './filters';
import { each, picture, type Picture, type Signal } from './picture';

/** A spectrum: the real and the imaginary part of each bin. */
export interface Bins {
  readonly re: Float64Array;
  readonly im: Float64Array;
}

/**
 * Takes a signal apart into frequencies.
 *
 * @param signal The signal, whose length is a power of two.
 * @returns Its bins: bin `k` and its twin `length - k` hold `k` cycles over the signal.
 * @throws {Error} Where the length is not a power of two.
 */
export function transform(signal: Signal): Bins {
  const size = signal.length;
  if (size < 2 || !Number.isInteger(Math.log2(size))) {
    throw new Error(`A spectrum needs a power of two values, and not ${size}.`);
  }
  const [re, im] = [each(signal, (value) => value), new Float64Array(size)];
  new Fft(size).run(re, im);
  return { re, im };
}

/**
 * Puts a signal together from its frequencies.
 *
 * @param bins The bins.
 * @returns The signal.
 */
export function inverse({ re, im }: Bins): Float64Array {
  const size = re.length;
  // The inverse transform is the forward one with the two parts exchanged, before and after.
  const [swappedRe, swappedIm] = [im.slice(), re.slice()];
  new Fft(size).run(swappedRe, swappedIm);
  return swappedIm.map((value) => value / size);
}

/**
 * The magnitudes of a signal's frequencies.
 *
 * @param signal The signal, whose length is a power of two.
 * @returns Bins 0 to half the length, a full-scale sinusoid reading 1 and a constant its own value.
 */
export function magnitudes(signal: Signal): Float64Array {
  const { re, im } = transform(signal);
  const half = signal.length / 2;
  return Float64Array.from({ length: half + 1 }, (_, bin) => (Math.hypot(re[bin] ?? 0, im[bin] ?? 0) * (bin === 0 || bin === half ? 1 : 2)) / signal.length);
}

/**
 * The magnitudes of a gray picture's frequencies, across and down.
 *
 * @param from The picture, whose sides are powers of two.
 * @returns A picture of the same size: pixel `(u, v)` is `u / width` cycles a pixel across and
 *   `v / height` down, what is past the middle counting as below 0. A grating makes two peaks that
 *   face each other.
 */
export function spectrum2d(from: Picture): Picture {
  const { width, height, data } = from;
  const rows = Array.from({ length: height }, (_, y) => transform(data.subarray(y * width, (y + 1) * width)));
  const columns = Array.from({ length: width }, (_, u) => {
    const [re, im] = [Float64Array.from(rows, (row) => row.re[u] ?? 0), Float64Array.from(rows, (row) => row.im[u] ?? 0)];
    new Fft(height).run(re, im);
    return { re, im };
  });
  return picture(width, height, 1, (u, v) => Math.hypot(columns[u]?.re[v] ?? 0, columns[u]?.im[v] ?? 0) / (width * height));
}

/**
 * The frequency of a bin.
 *
 * @param bin The bin.
 * @param size The transform's length.
 * @param rate Samples a second; 1 for a row of pixels, which answers cycles a pixel.
 * @returns The frequency.
 */
export function binFrequency(bin: number, size: number, rate = 1): number {
  return (bin * rate) / size;
}

/**
 * Moves a signal along, what leaves one end coming in at the other.
 *
 * @param signal The signal.
 * @param distance How many places, later or to the right.
 * @returns The moved signal.
 */
export function shift(signal: Signal, distance: number): Float64Array {
  return each(signal, (_, index) => read(signal, index - distance, 'wrap'));
}

/**
 * How far a move turns the phase of a frequency.
 *
 * @param frequency The frequency, in cycles a unit.
 * @param distance The move, in the same unit.
 * @returns Radians. In a picture it is the sum of those of the two axes.
 */
export function shiftPhase(frequency: number, distance: number): number {
  return -2 * Math.PI * frequency * distance;
}

/**
 * Averages a signal with a moved copy of it: a feedforward comb, or a duplicate at half opacity.
 *
 * @param signal The signal, taken to repeat.
 * @param distance The move.
 * @returns The average.
 */
export function comb(signal: Signal, distance: number): Float64Array {
  return each(signal, (value, index) => 0.5 * value + 0.5 * read(signal, index - distance, 'wrap'));
}

/**
 * What the average of a signal and its moved copy leaves of a frequency.
 *
 * @param frequency The frequency, in cycles a unit.
 * @param distance The move, in the same unit.
 * @returns The gain: 0 at half a cycle, 1 at a whole one.
 */
export function combGain(frequency: number, distance: number): number {
  return Math.abs(Math.cos(Math.PI * frequency * distance));
}

/**
 * The frequencies a comb removes.
 *
 * @param distance The move.
 * @param count How many to name.
 * @returns Them, the first at `1 / (2 * distance)` and `1 / distance` apart.
 */
export function combNulls(distance: number, count = 3): number[] {
  return Array.from({ length: count }, (_, index) => (index + 0.5) / distance);
}

/**
 * Removes a frequency with both of its bins: hum, or a screen's scan lines.
 *
 * @param signal The signal, whose length is a power of two.
 * @param bin The cycles over the signal's length.
 * @param width How many bins fade on each side, as half a cosine, so that the mask does not ring.
 * @returns The signal without it.
 */
export function notch(signal: Signal, bin: number, width = 1): Float64Array {
  const { re, im } = transform(signal);
  const size = signal.length;
  const keep = (index: number): number => {
    const far = Math.abs(Math.min(index, size - index) - bin);
    return far > width ? 1 : 0.5 - 0.5 * Math.cos((Math.PI * far) / (width + 1));
  };
  return inverse({ re: re.map((value, index) => value * keep(index)), im: im.map((value, index) => value * keep(index)) });
}

/**
 * Takes a signal apart window by window, which shows where each frequency is.
 *
 * @param signal The signal.
 * @param size The window's length, a power of two: the longer, the closer two frequencies are told apart.
 * @param hop The places between two windows.
 * @returns The {@link magnitudes} of each window under a Hann taper.
 */
export function spectrogram(signal: Signal, size: number, hop: number): Float64Array[] {
  return Array.from({ length: Math.max(0, Math.floor((signal.length - size) / hop) + 1) }, (_, window) =>
    magnitudes(Float64Array.from({ length: size }, (_value, index) => (1 - Math.cos((2 * Math.PI * index) / size)) * (signal[window * hop + index] ?? 0))),
  );
}

/**
 * Undoes a known blur or a known EQ, as far as the noise allows.
 *
 * @param signal The blurred signal, whose length is a power of two, taken to repeat.
 * @param kernel The blur's response to a single 1, its first value the one that stays in place.
 * @param lambda How much is given up where the blur left little: the larger, the calmer.
 * @returns The sharpened signal. What the blur removed whole stays gone.
 */
export function deconvolve(signal: Signal, kernel: Signal, lambda: number): Float64Array {
  const y = transform(signal);
  const h = transform(Float64Array.from({ length: signal.length }, (_, index) => kernel[index] ?? 0));
  const over = (bin: number): [number, number] => {
    const [a, b, c, d] = [y.re[bin] ?? 0, y.im[bin] ?? 0, h.re[bin] ?? 0, h.im[bin] ?? 0];
    const power = c * c + d * d + lambda;
    return [(a * c + b * d) / power, (b * c - a * d) / power];
  };
  return inverse({ re: y.re.map((_, bin) => over(bin)[0]), im: y.im.map((_, bin) => over(bin)[1]) });
}
