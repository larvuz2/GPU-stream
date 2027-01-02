/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The loose construction lines a sketch being drawn shows: what anyone blocks in before knowing
 * the subject. Each composition is a horizon with two of the other figures (a sun, a box in
 * perspective, a figure's gesture, hills, a tree, lines to a vanishing point), every point moved a
 * little by hand's worth of chance, and never the two figures of the composition before.
 * @module
 */

/** The width every composition is drawn in; its height follows the picture's shape. */
export const BOARD = 1000;

/** A source of chance from 0 to 1. */
type Chance = () => number;

/** A figure drawn about a middle point, `s` its size: its strokes as path data. */
type Figure = (x: number, y: number, s: number, chance: Chance) => string[];

/**
 * One smooth line through some points, each moved a little.
 *
 * @param points The points in order.
 * @param wobble How far each may move.
 * @param chance The source of chance.
 * @returns The path data.
 */
function line(points: readonly (readonly [number, number])[], wobble: number, chance: Chance): string {
  const moved = points.map(([x, y]) => [x + (chance() - 0.5) * wobble, y + (chance() - 0.5) * wobble] as const);
  const [first, ...rest] = moved;
  if (first === undefined) {
    return '';
  }
  let path = `M${first[0].toFixed(1)} ${first[1].toFixed(1)}`;
  rest.forEach(([x, y], index) => {
    const next = rest[index + 1];
    const [endX, endY] = next === undefined ? [x, y] : [(x + next[0]) / 2, (y + next[1]) / 2];
    path += ` Q${x.toFixed(1)} ${y.toFixed(1)} ${endX.toFixed(1)} ${endY.toFixed(1)}`;
  });
  return path;
}

/**
 * A loose ring, gone round a little more than once.
 *
 * @param x Its middle.
 * @param y Its middle.
 * @param rx Its half width.
 * @param ry Its half height.
 * @param chance The source of chance.
 * @returns The path data.
 */
function ring(x: number, y: number, rx: number, ry: number, chance: Chance): string {
  const start = chance() * Math.PI * 2;
  const points = Array.from({ length: 12 }, (_, step) => {
    const angle = start + (step / 10) * Math.PI * 2;
    return [x + Math.cos(angle) * rx, y + Math.sin(angle) * ry] as const;
  });
  return line(points, rx * 0.12, chance);
}

/** The figures a composition takes two of. */
const FIGURES: readonly Figure[] = [
  // A sun, or whatever round thing
  (x, y, s, chance) => [ring(x, y - s * 0.45, s * 0.32, s * 0.3, chance), ring(x, y - s * 0.45, s * 0.34, s * 0.12, chance)],
  // A box in perspective
  (x, y, s, chance) => {
    const w = s * 0.62;
    const h = s * 0.5;
    const dx = s * 0.34;
    const dy = -s * 0.24;
    const left = x - w * 0.7;
    const top = y - h * 0.4;
    const square = (ox: number, oy: number): string =>
      line(
        [
          [left + ox, top + oy],
          [left + w + ox, top + oy],
          [left + w + ox, top + h + oy],
          [left + ox, top + h + oy],
          [left + ox, top + oy - s * 0.04],
        ],
        s * 0.04,
        chance,
      );
    const edge = (ax: number, ay: number): string =>
      line(
        [
          [ax, ay],
          [ax + dx, ay + dy],
        ],
        s * 0.03,
        chance,
      );
    return [square(0, 0), square(dx, dy), edge(left, top), edge(left + w, top), edge(left + w, top + h)];
  },
  // A figure's gesture: head, spine, limbs
  (x, y, s, chance) => [
    ring(x + s * 0.04, y - s * 0.62, s * 0.12, s * 0.14, chance),
    line(
      [
        [x + s * 0.02, y - s * 0.46],
        [x - s * 0.12, y - s * 0.14],
        [x + s * 0.02, y + s * 0.14],
      ],
      s * 0.04,
      chance,
    ),
    line(
      [
        [x - s * 0.36, y - s * 0.06],
        [x - s * 0.06, y - s * 0.34],
        [x + s * 0.26, y - s * 0.24],
        [x + s * 0.44, y - s * 0.5],
      ],
      s * 0.04,
      chance,
    ),
    line(
      [
        [x - s * 0.24, y + s * 0.58],
        [x - s * 0.14, y + s * 0.3],
        [x + s * 0.02, y + s * 0.14],
        [x + s * 0.26, y + s * 0.3],
        [x + s * 0.22, y + s * 0.58],
      ],
      s * 0.04,
      chance,
    ),
  ],
  // Hills
  (x, y, s, chance) => [
    line(
      [
        [x - s * 0.8, y + s * 0.1],
        [x - s * 0.35, y - s * 0.55],
        [x + s * 0.1, y + s * 0.05],
      ],
      s * 0.08,
      chance,
    ),
    line(
      [
        [x - s * 0.15, y - s * 0.12],
        [x + s * 0.3, y - s * 0.4],
        [x + s * 0.8, y + s * 0.08],
      ],
      s * 0.08,
      chance,
    ),
  ],
  // A tree
  (x, y, s, chance) => [
    line(
      [
        [x - s * 0.06, y + s * 0.55],
        [x, y + s * 0.1],
        [x - s * 0.04, y - s * 0.2],
      ],
      s * 0.04,
      chance,
    ),
    line(
      [
        [x, y + s * 0.08],
        [x + s * 0.22, y - s * 0.2],
      ],
      s * 0.04,
      chance,
    ),
    ring(x, y - s * 0.42, s * 0.4, s * 0.3, chance),
  ],
  // Lines to a vanishing point
  (x, y, s, chance) =>
    [-0.9, -0.25, 0.45, 0.95].map((across) =>
      line(
        [
          [x, y - s * 0.3],
          [x + across * s * 0.8, y + s * 0.6],
        ],
        s * 0.03,
        chance,
      ),
    ),
];

/** One composition: its strokes, in the order they are drawn, and which figures it holds. */
export interface Composition {
  /** The strokes' path data. */
  strokes: string[];
  /** The places of its two figures among them all. */
  figures: readonly number[];
}

/**
 * Makes a composition.
 *
 * @param height The board's height.
 * @param before The figures of the composition before, which this one does not take.
 * @param chance The source of chance.
 * @returns The composition.
 */
export function compose(height: number, before: readonly number[], chance: Chance = Math.random): Composition {
  const left = FIGURES.map((_, place) => place).filter((place) => !before.includes(place));
  const figures = [0, 1].map(() => left.splice(Math.floor(chance() * left.length), 1)[0] ?? 0);
  const horizon = height * (0.6 + chance() * 0.08);
  const size = Math.min(height * 0.5, BOARD * 0.24);
  const sides = chance() < 0.5 ? [0.29, 0.71] : [0.71, 0.29];
  const strokes = [
    line(
      [
        [BOARD * 0.06, horizon],
        [BOARD * 0.36, horizon - height * 0.012],
        [BOARD * 0.66, horizon + height * 0.012],
        [BOARD * 0.94, horizon - height * 0.004],
      ],
      height * 0.02,
      chance,
    ),
    ...figures.flatMap((place, index) =>
      (FIGURES[place] ?? (() => []))(BOARD * (sides[index] ?? 0.5), horizon - size * 0.2, size, chance),
    ),
  ];
  return { strokes, figures };
}
