/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Automation and modulation (55 to 60): values that move by themselves.
 * @module
 */
import { gainOfDb } from './gain';

/**
 * A straight line from one value to another.
 *
 * @param from The first value.
 * @param to The last.
 * @param u How far it is, from 0 to 1.
 * @returns The value. Of decibels or stops it is a curve in amplitude or light.
 */
export function ramp(from: number, to: number, u: number): number {
  return (1 - u) * from + u * to;
}

/**
 * A fade that is a straight line in decibels.
 *
 * @param fromDb The first level.
 * @param toDb The last.
 * @param u How far it is, from 0 to 1.
 * @returns The gain.
 */
export function rampDb(fromDb: number, toDb: number, u: number): number {
  return gainOfDb(ramp(fromDb, toDb, u));
}

/**
 * An easing with the two handles of an animation program, and of CSS's `cubic-bezier`.
 *
 * @param x1 The first handle's time, from 0 to 1.
 * @param y1 Its value.
 * @param x2 The second's time.
 * @param y2 Its value.
 * @returns The easing, from 0 at 0 to 1 at 1.
 */
export function bezier(x1: number, y1: number, x2: number, y2: number): (u: number) => number {
  const along = (one: number, other: number, t: number): number => 3 * (1 - t) ** 2 * t * one + 3 * (1 - t) * t * t * other + t ** 3;
  return (u) => {
    let [low, high] = [0, 1];
    // The time rises along the curve, so halving finds it: forty times is past what a number holds.
    for (let turn = 0; turn < 40; turn += 1) {
      const middle = (low + high) / 2;
      if (along(x1, x2, middle) < u) {
        low = middle;
      } else {
        high = middle;
      }
    }
    return along(y1, y2, (low + high) / 2);
  };
}

/** A slow wave held to the beat. */
export interface LfoSettings {
  readonly bpm: number;
  /** The beats one cycle lasts. */
  readonly beats: number;
  /** The value it sways around. */
  readonly base?: number;
  readonly depth?: number;
  /** In radians. */
  readonly phase?: number;
}

/**
 * The frequency of a wave that lasts some beats.
 *
 * @param bpm Beats a minute.
 * @param beats The beats one cycle lasts.
 * @returns Hertz.
 */
export function lfoHertz(bpm: number, beats: number): number {
  return bpm / (60 * beats);
}

/**
 * A slow wave at a moment.
 *
 * @param second The moment.
 * @param settings Its speed and its range.
 * @returns The value.
 */
export function lfo(second: number, { bpm, beats, base = 0, depth = 1, phase = 0 }: LfoSettings): number {
  return base + depth * Math.sin(2 * Math.PI * lfoHertz(bpm, beats) * second + phase);
}

/** The shape of a note: three times in seconds, and a level. */
export interface Adsr {
  readonly attack: number;
  readonly decay: number;
  /** A level from 0 to 1, and not a time. */
  readonly sustain: number;
  readonly release: number;
}

/**
 * The envelope of a note, in straight lines.
 *
 * @param second The seconds since it began.
 * @param held How long it is held.
 * @param shape Its shape.
 * @returns From 0 to 1. A note let go early falls from where it was.
 */
export function adsr(second: number, held: number, { attack, decay, sustain, release }: Adsr): number {
  const open = (at: number): number => (at < attack ? at / attack : at < attack + decay ? ramp(1, sustain, (at - attack) / decay) : sustain);
  if (second < 0) {
    return 0;
  }
  return second < held ? open(second) : open(held) * Math.max(0, 1 - (second - held) / Math.max(1e-9, release));
}

/**
 * Keeps each value until the next: stepped automation, or hold keyframes.
 *
 * @param events Values with their moments, in order.
 * @param second The moment.
 * @param before What stands before the first.
 * @returns The value; at an event's very moment, already its own.
 */
export function stepAt(events: readonly (readonly [second: number, value: number])[], second: number, before = 0): number {
  return events.findLast(([at]) => at <= second)?.[1] ?? before;
}

/** One thing a macro turns. */
export interface Destination {
  readonly from: number;
  /** Under `from` to turn it the other way. */
  readonly to: number;
  /** `ratio` for even steps by ear or by eye, as a frequency or a light needs. */
  readonly law?: 'even' | 'ratio';
}

/**
 * Turns several things by one knob, each over a range of its own.
 *
 * @param u The knob, from 0 to 1.
 * @param destinations What it turns, by name.
 * @returns Each one's value.
 */
export function macro(u: number, destinations: Readonly<Record<string, Destination>>): Record<string, number> {
  return Object.fromEntries(Object.entries(destinations).map(([name, { from, to, law }]) => [name, law === 'ratio' ? from * (to / from) ** u : ramp(from, to, u)]));
}
