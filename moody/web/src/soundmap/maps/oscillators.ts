/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Oscillators and procedural textures (7 to 12). Every one reads a position `p`, in seconds for a
 * sound or in pixels across the bands for a picture, and answers a signed value from -1 to 1:
 * `gray` makes it one a screen shows.
 * @module
 */
import { each, noise, type Signal } from './picture';

/**
 * A sinusoid: a tone in time, soft bands across a picture.
 *
 * @param p The position.
 * @param frequency Cycles for each unit of it: hertz, or `1 / period` in pixels.
 * @param phase In radians.
 * @returns From -1 to 1.
 */
export function wave(p: number, frequency: number, phase = 0): number {
  return Math.cos(2 * Math.PI * frequency * p + phase);
}

/**
 * How far along a picture's bands a pixel lies.
 *
 * @param x The pixel's place across.
 * @param y Its place down.
 * @param angle The direction the bands follow one another in, in radians: 0 for upright bands.
 * @returns The position to give an oscillator.
 */
export function across(x: number, y: number, angle = 0): number {
  return x * Math.cos(angle) + y * Math.sin(angle);
}

/**
 * Makes a signed value one to show.
 *
 * @param value From -1 to 1.
 * @returns From 0 to 1, with silence at a half.
 */
export function gray(value: number): number {
  return (value + 1) / 2;
}

/** One sinusoid of a sum. */
export interface Partial {
  readonly frequency: number;
  readonly gain: number;
  readonly phase?: number;
  /** The direction of a picture's bands, in radians. */
  readonly angle?: number;
}

/**
 * Adds sinusoids, and clamps nothing on the way.
 *
 * @param partials The sinusoids.
 * @param x The moment, or a pixel's place across.
 * @param y Its place down.
 * @returns Their sum, which may pass 1.
 */
export function additive(partials: readonly Partial[], x: number, y = 0): number {
  return partials.reduce((sum, { frequency, gain, phase, angle }) => sum + gain * wave(across(x, y, angle), frequency, phase), 0);
}

/**
 * Reads one cycle kept in a table, over and over: a wavetable, or a texture that repeats.
 *
 * @param table The cycle, whose last value does not repeat the first.
 * @param phase The position in cycles, of which the whole part is dropped.
 * @returns The value, in a straight line between two.
 */
export function wavetable(table: Signal, phase: number): number {
  const place = (phase - Math.floor(phase)) * table.length;
  const index = Math.floor(place) % table.length;
  const here = table[index] ?? 0;
  return here + ((table[(index + 1) % table.length] ?? 0) - here) * (place - Math.floor(place));
}

/** A wave whose phase another moves. */
export interface Modulated {
  /** The wave's own cycles a unit. */
  readonly carrier: number;
  /** The other's. */
  readonly modulator: number;
  /** How far the phase moves, in radians. */
  readonly depth: number;
}

/**
 * A wave whose phase another moves: the bells of a phase modulation synthesizer, or wavy stripes.
 *
 * @param p The position.
 * @param modulated The two frequencies and the depth.
 * @returns From -1 to 1.
 */
export function phaseModulated(p: number, { carrier, modulator, depth }: Modulated): number {
  return wave(p, carrier, depth * Math.sin(2 * Math.PI * modulator * p));
}

/**
 * The same as a warp: how far to move the place the unmoved wave is read at.
 *
 * @param p The position.
 * @param modulated The two frequencies and the depth.
 * @returns The distance to add to it.
 */
export function warp(p: number, { carrier, modulator, depth }: Modulated): number {
  return (depth * Math.sin(2 * Math.PI * modulator * p)) / (2 * Math.PI * carrier);
}

/**
 * Multiplies two signed signals, which leaves the sum and the difference of their frequencies.
 *
 * @param one The first.
 * @param other The other.
 * @returns Their product.
 */
export function ringModulate(one: Signal, other: Signal): Float64Array {
  return each(one, (value, index) => value * (other[index] ?? 0));
}

/**
 * The same of two gray values, whose middle has to be taken out first.
 *
 * @param one From 0 to 1.
 * @param other From 0 to 1.
 * @returns The product, from 0 to 1.
 */
export function ringGray(one: number, other: number): number {
  return gray((2 * one - 1) * (2 * other - 1));
}

/** One grain or one particle. */
export interface Grain {
  readonly at: number;
  readonly life: number;
  /** A number by chance that stays its own, from 0 to 1: for its pitch, its place, its color. */
  readonly chance: number;
}

/**
 * Spreads short events over a stretch of time by chance, the same every time.
 *
 * @param rate Births a second.
 * @param life How long each lasts, in seconds.
 * @param seconds The stretch.
 * @param seed Another seed gives others.
 * @returns The events, in order. At a steady rate, `rate * life` of them are alive at once on average.
 */
export function grains(rate: number, life: number, seconds: number, seed = 1): Grain[] {
  const next = noise(seed);
  const made: Grain[] = [];
  for (let at = -Math.log(1 - next()) / rate; at < seconds; at -= Math.log(1 - next()) / rate) {
    made.push({ at, life, chance: next() });
  }
  return made;
}

/**
 * How loud, or how opaque, a grain is at a moment of its life.
 *
 * @param grain The grain.
 * @param second The moment.
 * @returns A smooth bump from 0 over 1 to 0; 0 outside its life.
 */
export function grainLevel({ at, life }: Grain, second: number): number {
  const age = (second - at) / life;
  return age <= 0 || age >= 1 ? 0 : 0.5 - 0.5 * Math.cos(2 * Math.PI * age);
}
