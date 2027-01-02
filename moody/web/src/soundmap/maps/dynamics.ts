/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Dynamics, keys, and adaptation (37 to 42): one signal decides how much another is changed.
 *
 * Levels are in a logarithmic unit: decibels for a sound, stops for light. The functions are the
 * same in both.
 * @module
 */
import { each, type Signal } from './picture';

/**
 * Flattens what is above a threshold.
 *
 * @param level The level, in decibels or in stops.
 * @param threshold The threshold, in the same unit.
 * @param ratio The units in for one unit out.
 * @returns The level.
 */
export function compress(level: number, threshold: number, ratio: number): number {
  return level <= threshold ? level : threshold + (level - threshold) / ratio;
}

/**
 * The same as a tone curve of linear light: a highlight shoulder.
 *
 * @param light The light, where 0.18 is a middle gray.
 * @param knee The light the shoulder begins at.
 * @param ratio The stops in for one stop out.
 * @returns The light.
 */
export function shoulder(light: number, knee: number, ratio: number): number {
  return light <= knee ? light : 2 ** compress(Math.log2(light), Math.log2(knee), ratio);
}

/**
 * Opens where a key is above a threshold: a luma key, or a gate without memory.
 *
 * @param key The level, or the brightness.
 * @param threshold The threshold.
 * @param soft How far above it the opening is whole; 0 for a hard edge.
 * @returns From 0, shut, to 1, open.
 */
export function gate(key: number, threshold: number, soft = 0): number {
  return soft > 0 ? Math.min(1, Math.max(0, (key - threshold) / soft)) : Number(key > threshold);
}

/** When a gate with memory opens and shuts. */
export interface GateSettings {
  /** The level it opens above. */
  readonly open: number;
  /** The level it shuts below, under the other, so that it does not chatter. */
  readonly close: number;
  /** The readings it stays open for after that. */
  readonly hold?: number;
}

/**
 * Gates with memory, as a studio's gate does.
 *
 * @param keys The level, reading by reading.
 * @param settings When it opens and shuts.
 * @returns 1 where it is open, and 0 elsewhere.
 */
export function gateHeld(keys: Signal, { open, close, hold = 0 }: GateSettings): Float64Array {
  let isOpen = false;
  let left = 0;
  return each(keys, (key) => {
    if (key > open) {
      isOpen = true;
      left = hold;
    } else if (isOpen && key < close) {
      isOpen = left > 0;
      left -= 1;
    }
    return Number(isOpen);
  });
}

/** How a key dims what it is not part of. */
export interface DuckSettings {
  /** The key's level where the dimming begins. */
  readonly from?: number;
  /** The level where it is whole. */
  readonly to?: number;
  /** How much is taken away then, from 0 to 1. */
  readonly depth?: number;
}

/**
 * The gain of a sidechain: a background that makes room for the drums.
 *
 * @param key The key's level, an RMS amplitude.
 * @param settings The range and the depth.
 * @returns What to multiply the other sound, or the background's linear light, by.
 */
export function duck(key: number, { from = 0.02, to = 0.2, depth = 0.75 }: DuckSettings = {}): number {
  return 1 - depth * Math.min(1, Math.max(0, (key - from) / (to - from)));
}

/**
 * The share of its last value a one-pole lag keeps at each step.
 *
 * @param step The seconds between two steps.
 * @param tau The time constant, in seconds.
 * @returns From 0 to 1.
 */
export function lagKeep(step: number, tau: number): number {
  return tau > 0 ? Math.exp(-step / tau) : 0;
}

/**
 * The time constant of a lag that is named by the time it takes to get nine tenths of the way, as
 * TouchDesigner's Lag CHOP is.
 *
 * @param seconds That time.
 * @returns The time constant: 2.303 of them make it.
 */
export function tauOf90(seconds: number): number {
  return seconds / Math.LN10;
}

/**
 * Follows a signal with a lag, its own for the way up and the way down.
 *
 * @param signal The signal.
 * @param step The seconds between two values.
 * @param rise The time constant up, in seconds.
 * @param fall The one down; the same where left out.
 * @param start Where it starts.
 * @returns The followed values.
 */
export function follow(signal: Signal, step: number, rise: number, fall = rise, start = 0): Float64Array {
  let held = start;
  return each(signal, (value) => {
    const keep = lagKeep(step, value > held ? rise : fall);
    held = keep * held + (1 - keep) * value;
    return held;
  });
}

/** How an automatic gain moves. */
export interface AdaptSettings {
  /** The level it aims for, in the levels' unit. */
  readonly target: number;
  /** How fast it may turn up, in units a second. */
  readonly up: number;
  /** How fast it may turn down. */
  readonly down: number;
  /** The most it turns either way. */
  readonly most?: number;
}

/**
 * Brings a level toward a target at a limited speed: automatic gain, or an eye getting used to the
 * light.
 *
 * @param levels The level, step by step, in decibels or in stops.
 * @param step The seconds between two.
 * @param settings The target and the speeds.
 * @returns The gain to add at each step, in the same unit.
 */
export function adapt(levels: Signal, step: number, { target, up, down, most = Infinity }: AdaptSettings): Float64Array {
  let gain = 0;
  return each(levels, (level) => {
    const wanted = Math.min(most, Math.max(-most, target - level));
    gain += Math.min(up * step, Math.max(-down * step, wanted - gain));
    return gain;
  });
}

/**
 * Blends what a process makes of a value with the value itself.
 *
 * @param value The value.
 * @param process The process.
 * @param amount From 0, the value alone, to 1.
 * @returns The blend.
 */
export function parallel(value: number, process: (value: number) => number, amount: number): number {
  return value + amount * (process(value) - value);
}
