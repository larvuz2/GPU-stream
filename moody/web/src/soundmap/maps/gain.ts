/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Gain, distortion, and tone curves (25 to 30): each value replaced by another, whatever its
 * neighbors are.
 * @module
 */
import type { Signal } from './picture';

/** The decibels of amplitude in one stop of light: a doubling. */
export const DB_PER_STOP = 20 * Math.log10(2);

/**
 * The factor of a fader.
 *
 * @param db Decibels of amplitude.
 * @returns What to multiply samples, or linear light, by.
 */
export function gainOfDb(db: number): number {
  return 10 ** (db / 20);
}

/**
 * The factor of an exposure.
 *
 * @param stops The stops.
 * @returns What to multiply linear light by.
 */
export function gainOfStops(stops: number): number {
  return 2 ** stops;
}

/**
 * Decibels as stops: -6.02 dB is one stop down.
 *
 * @param db Decibels of amplitude.
 * @returns The stops.
 */
export function stopsOfDb(db: number): number {
  return db / DB_PER_STOP;
}

/**
 * Adds a constant, which moves the average and no other frequency.
 *
 * @param value The value.
 * @param by What is added.
 * @returns Their sum, unclamped.
 */
export function offset(value: number, by: number): number {
  return value + by;
}

/**
 * Turns a picture's value over: for a sound from -1 to 1 it is the sign.
 *
 * @param value From 0 to 1, in the code values a signed signal was mapped to.
 * @returns Its negative. A half stays.
 */
export function invert(value: number): number {
  return 1 - value;
}

/**
 * Cuts off what is past a limit.
 *
 * @param value The value.
 * @param low The least.
 * @param high The most.
 * @returns The value between them.
 */
export function clip(value: number, low = -1, high = 1): number {
  return Math.min(high, Math.max(low, value));
}

/**
 * Makes a distortion's function of signed samples a tone curve for a channel from 0 to 1.
 *
 * @param bend The function, from -1 to 1 to the same.
 * @returns The curve.
 */
export function toneCurve(bend: (sample: number) => number): (value: number) => number {
  return (value) => (1 + bend(2 * value - 1)) / 2;
}

/**
 * Reads a curve kept in a table, in straight lines between its values, its ends held.
 *
 * @param table The curve at even steps from 0 to 1.
 * @param value Where to read, from 0 to 1.
 * @returns The value there.
 */
export function lookup(table: Signal, value: number): number {
  const place = clip(value, 0, 1) * (table.length - 1);
  const index = Math.min(table.length - 2, Math.floor(place));
  const here = table[index] ?? 0;
  return here + ((table[index + 1] ?? here) - here) * (place - index);
}

/**
 * The same table for a sample from -1 to 1.
 *
 * @param table The curve at even steps from 0 to 1.
 * @param sample The sample.
 * @returns From -1 to 1.
 */
export function lookupSigned(table: Signal, sample: number): number {
  return 2 * lookup(table, (sample + 1) / 2) - 1;
}

/**
 * Bends what is above a knee toward a ceiling it never reaches.
 *
 * @param value The value; a negative one is bent the same way on its own side.
 * @param knee Where the bend begins.
 * @param ceiling What it nears.
 * @returns The value, below the ceiling.
 */
export function softClip(value: number, knee = 0.6, ceiling = 1): number {
  const size = Math.abs(value);
  const room = ceiling - knee;
  return size <= knee ? value : Math.sign(value) * (knee + room * (1 - Math.exp(-(size - knee) / room)));
}
