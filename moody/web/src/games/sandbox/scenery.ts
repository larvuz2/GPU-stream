/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The scenery the game makes by code (`scenery` things): trees, rocks, plants, and buildings as
 * low-poly geometry, one merged mesh a kind, so a forest of one thing with a `count` is drawn in
 * one call.
 *
 * Each is built at its kind's natural size (`world.natural.kind`), standing on y 0, its front
 * toward +z, and is scaled to the thing's size by whoever shows it. A `color` given recolors its
 * main part: the leaves, the stone, the walls.
 * @module
 */
import { IcosahedronGeometry, type BufferGeometry } from 'three';
import { blob, limb, merged, painted, shade, slab, spike } from './art';
import type { SceneryKind } from './things';
import { seeded } from './things';
import { TOYS, type Builder, type Toy } from './toys';

/**
 * A lump with its corners pushed in and out, for stone.
 *
 * @param at Its middle.
 * @param radii Its half sizes.
 * @param color Its color.
 * @param seed What shapes it.
 * @returns The part.
 */
function stone(at: readonly [number, number, number], radii: readonly [number, number, number], color: string, seed: string): BufferGeometry {
  const geometry = new IcosahedronGeometry(1, 1);
  const position = geometry.getAttribute('position');
  const moved = new Map<string, number>();
  const next = seeded(seed);
  for (let i = 0; i < position.count; i += 1) {
    const x = position.getX(i);
    const y = position.getY(i);
    const z = position.getZ(i);
    // Corners that meet move together, so the lump stays closed.
    const key = `${x.toFixed(3)},${y.toFixed(3)},${z.toFixed(3)}`;
    const push = moved.get(key) ?? 0.72 + next() * 0.5;
    moved.set(key, push);
    position.setXYZ(i, x * push * radii[0] + at[0], y * push * radii[1] + at[1], z * push * radii[2] + at[2]);
  }
  return painted(geometry, color);
}

/** Each kind's parts, given the color of its main part. */
const PLANTS: Readonly<Record<Exclude<SceneryKind, Toy>, Builder>> = {
  tree: {
    color: '#4f8f3a',
    parts: (leaf) => [
      limb([0, 0, 0], [0, 2.3, 0], 0.32, 0.2, '#6b4a30', 7),
      limb([0, 1.7, 0], [0.7, 2.8, 0.1], 0.12, 0.07, '#6b4a30', 5),
      limb([0, 1.9, 0], [-0.6, 2.9, -0.2], 0.11, 0.06, '#6b4a30', 5),
      blob([0, 3.5, 0], [1.25, 1.1, 1.25], leaf),
      blob([0.9, 2.95, 0.15], [0.85, 0.72, 0.85], shade(leaf, -0.12)),
      blob([-0.85, 3.1, -0.3], [0.9, 0.75, 0.9], shade(leaf, -0.2)),
      blob([0.2, 4.3, -0.1], [0.85, 0.72, 0.85], shade(leaf, 0.14)),
      blob([-0.2, 3.05, 0.85], [0.75, 0.62, 0.7], shade(leaf, 0.06)),
    ],
  },
  pine: {
    color: '#2f6b47',
    parts: (leaf) => [
      limb([0, 0, 0], [0, 1.6, 0], 0.25, 0.18, '#5d3f2a', 7),
      spike([0, 1.1, 0], [0, 3.2, 0], 1.3, shade(leaf, -0.18), 9),
      spike([0, 2.2, 0], [0, 4.2, 0], 1.08, shade(leaf, -0.08), 9),
      spike([0, 3.25, 0], [0, 5.1, 0], 0.85, leaf, 9),
      spike([0, 4.25, 0], [0, 6, 0], 0.6, shade(leaf, 0.12), 9),
    ],
  },
  rock: {
    color: '#8b8f93',
    parts: (color) => [
      stone([0, 0.38, 0], [0.75, 0.55, 0.62], color, 'rock'),
      stone([0.55, 0.18, 0.3], [0.35, 0.26, 0.33], shade(color, -0.15), 'pebble'),
    ],
  },
  bush: {
    color: '#5b8c3e',
    parts: (leaf) => [
      blob([0, 0.42, 0], [0.45, 0.42, 0.45], leaf),
      blob([0.36, 0.3, 0.1], [0.32, 0.3, 0.32], shade(leaf, -0.15)),
      blob([-0.34, 0.33, -0.06], [0.34, 0.33, 0.34], shade(leaf, 0.1)),
      blob([0.02, 0.27, 0.36], [0.28, 0.27, 0.28], shade(leaf, -0.07)),
    ],
  },
  grass: {
    color: '#76a84a',
    parts: (color) => {
      const next = seeded('grass');
      return Array.from({ length: 11 }, (_, i) => {
        const x = (next() - 0.5) * 0.5;
        const z = (next() - 0.5) * 0.5;
        return spike([x, 0, z], [x * 1.5 + (next() - 0.5) * 0.12, 0.24 + next() * 0.22, z * 1.5], 0.035, shade(color, (i % 3) * 0.1 - 0.1), 3);
      });
    },
  },
  flowers: {
    color: '#ffcf3a',
    parts: (color) => {
      const next = seeded('flowers');
      return Array.from({ length: 7 }, () => {
        const x = (next() - 0.5) * 0.65;
        const z = (next() - 0.5) * 0.65;
        const tall = 0.2 + next() * 0.18;
        return [limb([x, 0, z], [x, tall, z], 0.012, 0.01, '#4f7d35', 4), blob([x, tall, z], [0.06, 0.04, 0.06], color, 0)];
      }).flat();
    },
  },
  log: {
    color: '#7a5434',
    parts: (color) => [
      limb([-1.2, 0.25, 0], [1.2, 0.25, 0], 0.26, 0.23, color, 9),
      limb([-1.21, 0.25, 0], [-1.19, 0.25, 0], 0.22, 0.22, '#c79a68', 9),
      limb([1.19, 0.25, 0], [1.21, 0.25, 0], 0.19, 0.19, '#c79a68', 9),
      limb([0.3, 0.4, 0], [0.45, 0.62, 0.12], 0.07, 0.05, shade(color, -0.2), 5),
    ],
  },
  stump: {
    color: '#7a5434',
    parts: (color) => [
      limb([0, 0, 0], [0, 0.5, 0], 0.4, 0.31, color, 9),
      limb([0, 0.5, 0], [0, 0.54, 0], 0.3, 0.3, '#c79a68', 9),
      limb([0.2, 0.1, 0.1], [0.55, 0, 0.3], 0.12, 0.04, shade(color, -0.15), 5),
    ],
  },
  fence: {
    color: '#9a7248',
    parts: (color) => [
      ...[-1.4, 0, 1.4].map((x) => slab([x, 0.55, 0], [0.14, 1.1, 0.14], shade(color, -0.2))),
      slab([0, 0.85, 0], [3, 0.14, 0.08], color),
      slab([0, 0.45, 0], [3, 0.14, 0.08], color),
    ],
  },
  cabin: {
    color: '#8a5a36',
    parts: (color) => [
      slab([0, 1.35, 0], [4.4, 2.7, 3.4], color),
      ...[0.3, 0.9, 1.5, 2.1].map((y) => slab([0, y, 0], [4.5, 0.08, 3.5], shade(color, -0.35))),
      slab([-1.15, 3.2, 0], [2.85, 0.2, 4], '#5a2f26', 0.52),
      slab([1.15, 3.2, 0], [2.85, 0.2, 4], '#4c271f', -0.52),
      slab([0, 3, 0], [1.9, 0.6, 3.38], shade(color, -0.1)),
      slab([-0.9, 0.95, 1.72], [0.95, 1.9, 0.08], '#3a2415'),
      slab([1.05, 1.5, 1.72], [1.1, 0.9, 0.08], '#ffd98a'),
      slab([1.05, 1.5, 1.77], [0.07, 0.9, 0.04], '#3a2415'),
      slab([1.05, 1.5, 1.77], [1.1, 0.07, 0.04], '#3a2415'),
      slab([1.45, 3.5, -0.8], [0.5, 1.2, 0.5], '#77706a'),
    ],
  },
  cactus: {
    color: '#3f8f5a',
    parts: (color) => [
      limb([0, 0, 0], [0, 2.45, 0], 0.22, 0.2, color, 8),
      blob([0, 2.45, 0], [0.2, 0.16, 0.2], color),
      limb([0.1, 1.1, 0], [0.55, 1.1, 0], 0.13, 0.13, color, 7),
      limb([0.5, 1.05, 0], [0.52, 1.9, 0], 0.14, 0.12, shade(color, -0.1), 7),
      limb([-0.1, 1.45, 0], [-0.5, 1.45, 0], 0.11, 0.11, color, 7),
      limb([-0.46, 1.4, 0], [-0.48, 2.05, 0], 0.12, 0.1, shade(color, 0.08), 7),
    ],
  },
  mountain: {
    color: '#6f7f8f',
    parts: (color) => [
      spike([0, -0.5, 0], [0, 26, 0], 24, color, 7),
      spike([14, -0.5, 4], [15, 17, 3], 16, shade(color, -0.12), 6),
      spike([-15, -0.5, -3], [-17, 19, -2], 17, shade(color, 0.08), 6),
      spike([0, 18.3, 0], [0, 26.1, 0], 7.3, '#eef3f8', 7),
    ],
  },
  tent: {
    color: '#c9612f',
    parts: (color) => [
      slab([-0.55, 0.75, 0], [1.85, 0.07, 2.8], color, 0.94),
      slab([0.55, 0.75, 0], [1.85, 0.07, 2.8], shade(color, -0.18), -0.94),
      spike([0, 0, -1.3], [0, 1.45, -1.3], 0.9, shade(color, -0.45), 3),
      limb([0, 0, 1.42], [0, 1.55, 1.42], 0.035, 0.03, '#5d3f2a', 5),
    ],
  },
  crate: {
    color: '#b5854d',
    parts: (color) => {
      const frame = shade(color, -0.3);
      return [
        slab([0, 0.5, 0], [0.92, 0.92, 0.92], color),
        ...[-0.46, 0.46].flatMap((a) => [
          ...[-0.46, 0.46].map((b) => slab([a, 0.5, b], [0.09, 1, 0.09], frame)),
          ...[0.04, 0.96].flatMap((y) => [slab([a, y, 0], [0.09, 0.09, 1], frame), slab([0, y, a], [1, 0.09, 0.09], frame)]),
        ]),
      ];
    },
  },
  barrel: {
    color: '#a2442f',
    parts: (color) => [
      limb([0, 0, 0], [0, 0.55, 0], 0.33, 0.4, color, 12),
      limb([0, 0.55, 0], [0, 1.1, 0], 0.4, 0.33, color, 12),
      ...[0.12, 0.55, 0.98].map((y) => limb([0, y - 0.04, 0], [0, y + 0.04, 0], y === 0.55 ? 0.42 : 0.37, y === 0.55 ? 0.42 : 0.37, '#4a4f55', 12)),
    ],
  },
};

/** Every kind's builder. */
const BUILDERS: Readonly<Record<SceneryKind, Builder>> = { ...PLANTS, ...TOYS };

/**
 * Builds a kind's geometry.
 *
 * @param kind Which piece.
 * @param color What recolors its main part, or `null` for its own.
 * @returns The merged geometry, at the kind's natural size.
 */
export function sceneryGeometry(kind: SceneryKind, color: string | null): BufferGeometry {
  const builder = BUILDERS[kind];
  return merged(builder.parts(color ?? builder.color));
}
