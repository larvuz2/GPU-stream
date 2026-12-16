/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The paths and percentage keyframes of blushmoody-happy.svg in the wordmark's grid.
 * Both the chat face and the wordmark use the logo clock, including pause and reduced motion.
 * @module
 */
import type { Point } from './moody';

/** Length of one smile, including the still frames at either end. */
export const BLUSH_SECONDS = 3.6;

/** One track of the SVG, with the same cubic-bezier(.4, 0, .22, 1) between each pair of keys. */
function track(time: number, ...keys: [number, number][]): number {
  let [start, from] = keys[0] ?? [0, 0];
  if (time <= start) return from;
  for (const [end, to] of keys.slice(1)) {
    if (time < end) {
      if (from === to) return from;
      const x = (time - start) / (end - start);
      let low = 0;
      let high = 1;
      for (let i = 0; i < 12; i++) {
        const t = (low + high) / 2;
        const u = 1 - t;
        if (3 * u * u * t * 0.4 + 3 * u * t * t * 0.22 + t ** 3 < x) low = t;
        else high = t;
      }
      const t = (low + high) / 2;
      return from + (to - from) * t * t * (3 - 2 * t);
    }
    start = end;
    from = to;
  }
  return from;
}

/**
 * Draws the eyes around the midpoint of the two o's. Narrow the cheeks inside the wordmark
 * so the tilt clears both the d and the edges of the small chat badge.
 *
 * @param seconds Elapsed time in the animation.
 * @returns The face rectangles, rotated around their shared center.
 */
export function blush(seconds: number): Point[] {
  const t = seconds * 100 / BLUSH_SECONDS;
  const dip = track(t, [19, 0], [26, 1], [37, 0]);
  const lift = track(t, [19, 0], [26, 0.32], [37, -0.48], [45, 0], [53, -0.24], [63, 0], [74, 0.18], [86, 0]);
  const angle = track(t, [26, 0], [37, -12], [45, -9], [53, -8], [63, -9], [74, 2], [86, 0]) * Math.PI / 180;
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  const sx = 1 + 0.03 * dip;
  const sy = 1 - 0.09 * dip;
  const frame: Point[] = [];
  const rect = (x: number, y: number, w: number, h: number, opacity = 1, color?: string): void => {
    if (opacity <= 0 || h <= 0) return;
    frame.push([
      -1.5 + cos * x * sx - sin * y * sy, lift + sin * x * sx + cos * y * sy,
      opacity, w * sx, h * sy, angle, color,
    ]);
  };
  const spread = track(t, [23, 2.5], [36, 3], [66, 3], [79, 2.5]);
  const lid = track(t, [19, 0], [26, 1.4], [36, 0], [64, 0], [72, 1.4], [82, 0]);
  const lower = track(t, [19, 1], [26, 0.3], [30, 0], [68, 0], [72, 0.3], [82, 1]);
  const visible = track(t, [26, 1], [30, 0], [68, 0], [72, 1]);
  for (const x of [-spread, spread]) {
    rect(x, lid - 1.5, 2, 1);
    rect(x, lower * 1.5, 2, lower, visible);
    for (const side of [-1.5, 1.5]) {
      rect(x + side, lid - 0.5, 1, 1);
      rect(x + side, lower * 0.5, 1, lower, visible);
    }
  }
  const smile = track(t, [28, 0], [39, 1.12], [46, 1], [63, 1], [72, 0]);
  const opacity = track(t, [28, 0], [32, 1], [68, 1], [72, 0]);
  const corner = track(t, [31, 1], [39, 0], [63, 0], [72, 1]);
  rect(0, 2 + 0.5 * smile, 2 * smile, smile, opacity);
  const pink = track(t, [33, 0], [41, 1], [61, 1], [71, 0]);
  const scale = track(t, [33, 0.8], [41, 1.05], [47, 1], [61, 1], [71, 0.8]);
  for (const side of [-1, 1]) {
    rect(side * 1.5 * smile, 2 + (corner - 0.5) * smile, smile, smile, opacity);
    rect(side * 4.5 * scale, 2.625 * scale, 2 * scale, 1.25 * scale, pink, '#e57ca7');
  }
  return frame;
}
