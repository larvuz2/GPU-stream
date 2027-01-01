/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Measurement and delivery (73 to 78).
 * @module
 */
import { LUMA } from './mixing';
import { each, type Signal } from './picture';

/**
 * Counts the values that lie in each of some even bins.
 *
 * @param values The samples, or a channel's pixels.
 * @param bins How many bins.
 * @param low The lowest bin's lower edge.
 * @param high The highest one's upper edge, which counts as inside it.
 * @returns The counts. What is outside is not counted.
 */
export function histogram(values: Signal, bins: number, low = 0, high = 1): Float64Array {
  const counts = new Float64Array(bins);
  for (const value of Array.from(values)) {
    const place = ((value - low) * bins) / (high - low);
    if (place >= 0 && place <= bins) {
      const bin = Math.min(bins - 1, Math.floor(place));
      counts[bin] = (counts[bin] ?? 0) + 1;
    }
  }
  return counts;
}

/**
 * Where a stereo sample is drawn on a goniometer.
 *
 * @param left The left sample.
 * @param right The right.
 * @returns Across, the side, and up, the mid. A mono sound is an upright line.
 */
export function goniometer(left: number, right: number): [side: number, mid: number] {
  return [(left - right) / 2, (left + right) / 2];
}

/**
 * Where a color is drawn on a vectorscope.
 *
 * @param red Red.
 * @param green Green.
 * @param blue Blue.
 * @returns Blue's distance from the neutral and red's, each from -0.5 to 0.5. Every gray is the middle.
 */
export function vectorscope(red: number, green: number, blue: number): [blue: number, red: number] {
  const neutral = LUMA[0] * red + LUMA[1] * green + LUMA[2] * blue;
  return [(blue - neutral) / (2 * (1 - LUMA[2])), (red - neutral) / (2 * (1 - LUMA[0]))];
}

/**
 * The root of the mean square: a sound's level, or, against a reference, how far a picture is off.
 *
 * @param values The values.
 * @param reference What is taken from them first.
 * @returns The RMS.
 */
export function rms(values: Signal, reference?: Signal): number {
  let sum = 0;
  for (let index = 0; index < values.length; index += 1) {
    sum += ((values[index] ?? 0) - (reference?.[index] ?? 0)) ** 2;
  }
  return Math.sqrt(sum / Math.max(1, values.length));
}

/**
 * Takes one version from another: a null test, or a Difference blend.
 *
 * @param one The first.
 * @param other The other, lined up with it.
 * @returns The distance at each place, and the largest, which a black preview hides.
 */
export function nullTest(one: Signal, other: Signal): { readonly distance: Float64Array; readonly largest: number } {
  const distance = each(one, (value, index) => Math.abs(value - (other[index] ?? 0)));
  return { distance, largest: distance.reduce((most, value) => Math.max(most, value), 0) };
}

/**
 * Sends a value through gains one after the other.
 *
 * @param value The value.
 * @param gains The gains.
 * @param ceiling What each stage cuts at: none in floating point, 1 on a bus or in a file of whole numbers.
 * @returns What comes out.
 */
export function throughStages(value: number, gains: readonly number[], ceiling = Infinity): number {
  return gains.reduce((held, gain) => Math.min(ceiling, held * gain), value);
}

/**
 * The cosine transform of some values, whose inverse is its own transpose.
 *
 * @param values The values.
 * @param back Whether to go back.
 * @returns The weights, or the values.
 */
function cosines(values: Signal, back: boolean): Float64Array {
  const { length } = values;
  const basis = (bin: number, place: number): number => Math.sqrt((bin === 0 ? 1 : 2) / length) * Math.cos((Math.PI * bin * (place + 0.5)) / length);
  return each(values, (_, out) => {
    let sum = 0;
    for (let at = 0; at < length; at += 1) {
      sum += (values[at] ?? 0) * (back ? basis(at, out) : basis(out, at));
    }
    return sum;
  });
}

/** A block as a coder keeps it. */
export interface Coded {
  /** The whole numbers that are stored, most of them 0. */
  readonly codes: Float64Array;
  /** What is made of them again. */
  readonly values: Float64Array;
}

/**
 * Codes a square block of a picture as JPEG does, but for the packing of the numbers.
 *
 * @param block The values, row by row: 64 in JPEG.
 * @param step The size of the steps its weights are rounded to. JPEG has one for each weight.
 * @returns The codes, and the block they give.
 */
export function codeBlock(block: Signal, step: number): Coded {
  const side = Math.round(Math.sqrt(block.length));
  const both = (values: Signal, back: boolean): Float64Array => {
    const turned = (from: Signal): Float64Array => each(from, (_, index) => from[(index % side) * side + Math.floor(index / side)] ?? 0);
    const rows = (from: Float64Array): Float64Array => Float64Array.from(Array.from({ length: side }, (_, row) => [...cosines(from.subarray(row * side, (row + 1) * side), back)]).flat());
    return turned(rows(turned(rows(each(values, (value) => value)))));
  };
  const codes = both(block, false).map((weight) => Math.round(weight / step));
  return { codes, values: both(codes.map((code) => code * step), true) };
}

/**
 * Codes a sound in blocks that overlap by half, as Opus and its kin do, but for what they know of
 * hearing and the packing of the numbers.
 *
 * @param signal The sound.
 * @param size The weights a block: 120 to 960 in Opus at 48 kHz.
 * @param step The size of the steps its weights are rounded to.
 * @returns The codes, block after block, and the sound they give.
 */
export function codeSound(signal: Signal, size: number, step: number): Coded {
  const blocks = Math.ceil(signal.length / size) + 1;
  const codes = new Float64Array(blocks * size);
  const values = new Float64Array(signal.length);
  const window = (index: number): number => Math.sin((Math.PI * (index + 0.5)) / (2 * size));
  const basis = (bin: number, index: number): number => Math.sqrt(2 / size) * Math.cos((Math.PI / size) * (index + 0.5 + size / 2) * (bin + 0.5));
  for (let block = 0; block < blocks; block += 1) {
    const start = (block - 1) * size;
    for (let bin = 0; bin < size; bin += 1) {
      let sum = 0;
      for (let index = 0; index < 2 * size; index += 1) {
        sum += window(index) * (signal[start + index] ?? 0) * basis(bin, index);
      }
      const code = Math.round(sum / step);
      codes[block * size + bin] = code;
      for (let index = Math.max(0, -start); code !== 0 && index < Math.min(2 * size, signal.length - start); index += 1) {
        values[start + index] = (values[start + index] ?? 0) + window(index) * code * step * basis(bin, index);
      }
    }
  }
  return { codes, values };
}
