/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pure curves and noise every layer is animated with. Nothing here keeps state or reads a
 * clock: the same arguments give the same number in every page, which is what lets frames be
 * rendered out of order.
 * @module
 */

/** Keeps a value within `low` and `high`. */
export function clamp(value: number, low = 0, high = 1): number {
  return Math.min(high, Math.max(low, value));
}

/** How far `t` is through the stretch from `from`, lasting `duration`, as 0 to 1. */
export function progress(t: number, from: number, duration: number): number {
  return duration <= 0 ? (t >= from ? 1 : 0) : clamp((t - from) / duration);
}

/** Fast start, soft landing. */
export function easeOut(p: number): number {
  return 1 - (1 - p) ** 3;
}

/** Soft start and landing with the minimum-jerk profile of a reaching hand. */
export function reach(p: number): number {
  return p * p * p * (10 - 15 * p + 6 * p * p);
}

/** A damped spring from 0 to 1, `t` seconds after it was let go; it overshoots a little. */
export function spring(t: number, frequency = 15, damping = 0.68): number {
  if (t <= 0) {
    return 0;
  }
  const damped = frequency * Math.sqrt(1 - damping * damping);
  const decay = Math.exp(-damping * frequency * t);
  return 1 - decay * (Math.cos(damped * t) + ((damping * frequency) / damped) * Math.sin(damped * t));
}

/** A number from 0 to 1 that is always the same for the same pair of integers. */
export function hash(x: number, y = 0): number {
  let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** Smooth value noise, 0 to 1. */
export function noise(x: number, y: number): number {
  const xi = Math.floor(x);
  const yi = Math.floor(y);
  const u = (x - xi) * (x - xi) * (3 - 2 * (x - xi));
  const v = (y - yi) * (y - yi) * (3 - 2 * (y - yi));
  const top = hash(xi, yi) * (1 - u) + hash(xi + 1, yi) * u;
  const bottom = hash(xi, yi + 1) * (1 - u) + hash(xi + 1, yi + 1) * u;
  return top * (1 - v) + bottom * v;
}

/** Four octaves of {@link noise}, 0 to 1. */
export function fbm(x: number, y: number): number {
  return noise(x, y) * 0.53 + noise(x * 2.1, y * 2.1) * 0.27 + noise(x * 4.3, y * 4.3) * 0.13 + noise(x * 8.7, y * 8.7) * 0.07;
}
