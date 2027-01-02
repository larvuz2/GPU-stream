/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Delay, echoes, and feedback (49 to 54), along time for a sound and for each pixel of a film, and
 * along a row for copies that lie beside each other.
 * @module
 */
import { readAt } from './editing';
import { each, picture, type Picture, type Signal } from './picture';

/**
 * The weights of a few copies, each weaker than the last.
 *
 * @param first The weight of what is not delayed.
 * @param ratio What each copy has of the one before.
 * @param count How many, with the first.
 * @returns The weights.
 */
export function echoWeights(first: number, ratio: number, count: number): number[] {
  return Array.from({ length: count }, (_, index) => first * ratio ** index);
}

/**
 * Adds delayed copies of what comes in: a delay with taps, or After Effects' Echo in Add mode. The
 * trail ends with the last.
 *
 * @param signal The signal.
 * @param distance The delay between two copies, in samples or frames.
 * @param weights Each copy's weight, the first for what is not delayed.
 * @returns The sum.
 */
export function echo(signal: Signal, distance: number, weights: readonly number[]): Float64Array {
  return each(signal, (_, index) => weights.reduce((total, weight, copy) => total + weight * (signal[index - copy * distance] ?? 0), 0));
}

/**
 * Adds what came out a while ago to what comes in: a feedback delay, or a feedback loop of frames.
 * The trail never quite ends.
 *
 * @param signal The signal.
 * @param distance The loop's delay, in samples or frames.
 * @param keep The gain of the loop, which has to stay under 1.
 * @param gain The gain of what comes in.
 * @returns What comes out.
 */
export function feedback(signal: Signal, distance: number, keep: number, gain = 1): Float64Array {
  const out = new Float64Array(signal.length);
  for (let index = 0; index < out.length; index += 1) {
    out[index] = gain * (signal[index] ?? 0) + keep * (out[index - distance] ?? 0);
  }
  return out;
}

/**
 * The gain of a loop whose trail is to lose half in a time of your choice, whatever the frame rate.
 *
 * @param interval The seconds between two passes: `1 / fps` for a loop of one frame.
 * @param halfLife The seconds to half.
 * @returns The gain.
 */
export function persistence(interval: number, halfLife: number): number {
  return 2 ** (-interval / halfLife);
}

/**
 * Reads a signal a while ago, the while changing all the time.
 *
 * @param signal The signal.
 * @param delay The delay at a place, in values.
 * @returns The signal, its pitch bent wherever the delay moves.
 */
export function modulatedDelay(signal: Signal, delay: (index: number) => number): Float64Array {
  return each(signal, (_, index) => readAt(signal, index - Math.max(0, delay(index))));
}

/**
 * Gives every pixel its own delay, in frames: a slit scan, or time displacement.
 *
 * @param frames The film so far, the newest last, all of one size.
 * @param delay How many frames ago a pixel is from.
 * @returns The picture.
 */
export function slitScan(frames: readonly Picture[], delay: (x: number, y: number) => number): Picture {
  const { width, height, channels } = frames.at(-1) ?? picture(1, 1);
  return picture(width, height, channels, (x, y, channel) => {
    const place = (y * width + x) * channels + channel;
    const time = Math.min(frames.length - 1, Math.max(0, frames.length - 1 - delay(x, y)));
    const [older, newer] = [frames[Math.floor(time)]?.data[place] ?? 0, frames[Math.ceil(time)]?.data[place] ?? 0];
    return older + (newer - older) * (time % 1);
  });
}

/**
 * Sends each echo to the other side: left and right, or two color channels.
 *
 * @param left The left channel.
 * @param right The right channel.
 * @param distance The delay, in samples or frames.
 * @param keep The gain of each pass.
 * @returns Both channels.
 */
export function pingPong(left: Signal, right: Signal, distance: number, keep: number): [Float64Array, Float64Array] {
  const [one, other] = [new Float64Array(left.length), new Float64Array(left.length)];
  for (let index = 0; index < left.length; index += 1) {
    one[index] = (left[index] ?? 0) + keep * (other[index - distance] ?? 0);
    other[index] = (right[index] ?? 0) + keep * (one[index - distance] ?? 0);
  }
  return [one, other];
}

/** How a flanger's copy moves. */
export interface FlangerSettings {
  /** The middle of the move, in samples or pixels. */
  readonly base: number;
  /** How far it goes to either side. */
  readonly depth: number;
  /** Cycles a value: `hertz / sampleRate`. */
  readonly rate: number;
  /** The copy's share, from 0 to 1. */
  readonly amount?: number;
}

/**
 * Mixes a signal with a copy whose distance sways.
 *
 * @param signal The signal.
 * @param settings The sway.
 * @returns The mix, whose nulls lie `1 / distance` apart and move with it.
 */
export function flanger(signal: Signal, { base, depth, rate, amount = 0.5 }: FlangerSettings): Float64Array {
  const copy = modulatedDelay(signal, (index) => base + depth * Math.sin(2 * Math.PI * rate * index));
  return each(signal, (value, index) => (1 - amount) * value + amount * (copy[index] ?? 0));
}
