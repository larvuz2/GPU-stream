/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The made-by-code pieces games are played with, as scenery kinds: vehicles, things to collect,
 * crops, a fish and a slime, a tower and a flag, and board-game men.
 *
 * Each follows `scenery.ts`'s rule: low-poly parts at the kind's natural size
 * (`world.natural.kind`), on y 0, front toward +z, its main part taking the thing's `color`. So
 * every one of them scatters, spins, bobs, takes damage, and costs one draw call as scenery does.
 * A vehicle is also what a player rides (`play.ride`).
 * @module
 */
import { IcosahedronGeometry, type BufferGeometry } from 'three';
import { blob, limb, painted, shade, slab, spike, type Point } from './art';

/** A kind's color and parts. */
export interface Builder {
  color: string;
  parts: (color: string) => BufferGeometry[];
}

/** The kinds built here. */
export type Toy =
  | 'car' | 'truck' | 'boat' | 'ship' | 'plane' | 'fish' | 'slime' | 'coin' | 'gem' | 'heart' | 'star' | 'bomb' | 'flag' | 'tower' | 'cloud'
  | 'carrot' | 'tomato' | 'pumpkin' | 'wheat' | 'sprout' | 'pawn' | 'rook' | 'knight' | 'bishop' | 'queen' | 'king' | 'disc';

const DARK = '#23262d';
const GLASS = '#9fd8ff';
const WOOD = '#8a5a36';
const LEAF = '#4f9a3a';
const SOIL = '#7a5434';

/** Four wheels, their hubs, at the given half spread and lengths. */
function wheels(x: number, z: number, radius: number): BufferGeometry[] {
  return [-x, x].flatMap((side) =>
    [-z, z].flatMap((along) => [
      limb([side - 0.12, radius, along], [side + 0.12, radius, along], radius, radius, DARK, 12),
      limb([side + (side < 0 ? -0.13 : 0.11), radius, along], [side + (side < 0 ? -0.11 : 0.13), radius, along], radius * 0.45, radius * 0.45, '#c9ced6', 8),
    ]),
  );
}

/** A faceted ball. */
function ball(at: Point, radius: number, color: string, detail = 1): BufferGeometry {
  return painted(new IcosahedronGeometry(radius, detail).translate(at[0], at[1], at[2]), color);
}

/** A round board-game man's foot and neck. */
function base(color: string, top: number): BufferGeometry[] {
  return [
    limb([0, 0, 0], [0, 0.1, 0], 0.28, 0.28, shade(color, -0.15), 14),
    limb([0, 0.1, 0], [0, 0.2, 0], 0.23, 0.2, color, 14),
    limb([0, 0.2, 0], [0, top, 0], 0.17, 0.09, color, 12),
  ];
}

/** Leaves fanned up from a point. */
function leaves(at: Point, long: number, color: string): BufferGeometry[] {
  return [0, 1, 2, 3, 4].map((i) => {
    const turn = (i / 5) * Math.PI * 2;
    return spike(at, [at[0] + Math.cos(turn) * long * 0.5, at[1] + long, at[2] + Math.sin(turn) * long * 0.5], long * 0.16, shade(color, (i % 2) * 0.15), 4);
  });
}

/** Every toy's builder. */
export const TOYS: Readonly<Record<Toy, Builder>> = {
  car: {
    color: '#e8453c',
    parts: (color) => [
      slab([0, 0.52, 0], [1.4, 0.42, 2.7], color),
      slab([0, 0.9, -0.2], [1.2, 0.4, 1.35], GLASS),
      slab([0, 1.14, -0.25], [1.24, 0.1, 1.1], color),
      slab([0, 0.76, 0.95], [1.2, 0.08, 0.75], shade(color, 0.18)),
      slab([0, 0.86, -1.3], [1.45, 0.08, 0.3], shade(color, -0.25)),
      slab([0, 0.36, 1.37], [1.3, 0.18, 0.08], DARK),
      slab([-0.45, 0.6, 1.37], [0.26, 0.14, 0.04], '#fff6b0'),
      slab([0.45, 0.6, 1.37], [0.26, 0.14, 0.04], '#fff6b0'),
      slab([-0.45, 0.6, -1.37], [0.26, 0.14, 0.04], '#ff2b2b'),
      slab([0.45, 0.6, -1.37], [0.26, 0.14, 0.04], '#ff2b2b'),
      ...wheels(0.72, 0.9, 0.34),
    ],
  },
  truck: {
    color: '#3b82f6',
    parts: (color) => [
      slab([0, 0.95, 1.25], [1.8, 1.2, 1.3], color),
      slab([0, 1.3, 1.92], [1.6, 0.45, 0.06], GLASS),
      slab([0, 0.6, -0.4], [1.8, 0.35, 2.3], shade(color, -0.3)),
      slab([0, 1.35, -0.5], [1.85, 1.15, 2.1], '#e9e4d8'),
      ...wheels(0.9, 1.25, 0.42),
    ],
  },
  boat: {
    color: '#d94f30',
    parts: (color) => [
      slab([0, 0.28, -0.2], [1.5, 0.45, 2.1], color),
      spike([0, 0.28, 0.85], [0, 0.34, 1.55], 0.66, color, 4),
      slab([0, 0.52, -0.2], [1.62, 0.1, 2.14], '#f4efe4'),
      slab([0, 0.6, -0.2], [1.2, 0.08, 1.7], WOOD),
      limb([0, 0.55, 0], [0, 2.7, 0], 0.05, 0.035, SOIL, 6),
      spike([0.06, 0.9, 0], [0.06, 2.65, 0], 0.55, '#fbf7ee', 3),
      slab([0.14, 2.82, 0], [0.34, 0.2, 0.03], color),
    ],
  },
  ship: {
    color: '#e8ecf4',
    parts: (color) => [
      spike([0, 0.35, -0.6], [0, 0.35, 1.25], 0.42, color, 8),
      limb([0, 0.35, -0.95], [0, 0.35, -0.55], 0.3, 0.42, shade(color, -0.2), 8),
      blob([0, 0.62, 0.05], [0.2, 0.2, 0.42], '#37c8ff'),
      slab([-0.72, 0.3, -0.5], [0.9, 0.08, 0.55], '#e8453c', 0.14),
      slab([0.72, 0.3, -0.5], [0.9, 0.08, 0.55], '#e8453c', -0.14),
      slab([0, 0.68, -0.8], [0.08, 0.45, 0.35], '#e8453c'),
      limb([-1.12, 0.36, -0.75], [-1.12, 0.36, -0.1], 0.08, 0.05, DARK, 6),
      limb([1.12, 0.36, -0.75], [1.12, 0.36, -0.1], 0.08, 0.05, DARK, 6),
      spike([0, 0.35, -0.95], [0, 0.35, -1.4], 0.24, '#ffb020', 8),
    ],
  },
  plane: {
    color: '#f2b705',
    parts: (color) => [
      limb([0, 0.45, -1.1], [0, 0.45, 1], 0.18, 0.34, color, 10),
      blob([0, 0.45, 1], [0.34, 0.34, 0.24], shade(color, -0.2)),
      slab([0, 0.42, 0.35], [3.2, 0.08, 0.65], '#e8453c'),
      slab([0, 0.5, -1.05], [1.3, 0.06, 0.35], '#e8453c'),
      slab([0, 0.8, -1.05], [0.07, 0.55, 0.35], color),
      blob([0, 0.76, 0.15], [0.2, 0.18, 0.34], GLASS),
      slab([0, 0.45, 1.27], [0.08, 0.95, 0.05], DARK),
    ],
  },
  fish: {
    color: '#ff8a2b',
    parts: (color) => [
      blob([0, 0.22, 0.05], [0.16, 0.2, 0.42], color),
      blob([0, 0.16, 0.1], [0.13, 0.13, 0.32], shade(color, 0.45)),
      spike([0, 0.22, -0.55], [0, 0.22, -0.25], 0.22, shade(color, -0.2), 3),
      spike([0, 0.34, -0.05], [0, 0.52, -0.2], 0.12, shade(color, -0.2), 3),
      ball([0.13, 0.27, 0.3], 0.045, DARK, 0),
      ball([-0.13, 0.27, 0.3], 0.045, DARK, 0),
    ],
  },
  slime: {
    color: '#6bd14b',
    parts: (color) => [
      blob([0, 0.34, 0], [0.5, 0.38, 0.5], color, 2),
      blob([0, 0.62, 0], [0.3, 0.2, 0.3], shade(color, 0.12), 2),
      ...[-0.17, 0.17].flatMap((x) => [ball([x, 0.5, 0.42], 0.11, '#ffffff'), ball([x, 0.5, 0.52], 0.05, DARK, 0)]),
    ],
  },
  coin: {
    color: '#ffc21a',
    parts: (color) => [
      limb([0, 0.35, -0.06], [0, 0.35, 0.06], 0.35, 0.35, color, 18),
      limb([0, 0.35, -0.08], [0, 0.35, 0.08], 0.25, 0.25, shade(color, 0.35), 18),
      slab([0, 0.35, 0], [0.07, 0.3, 0.18], shade(color, -0.15)),
    ],
  },
  gem: {
    color: '#22d3ee',
    parts: (color) => [
      spike([0, 0.45, 0], [0, 0.8, 0], 0.3, shade(color, 0.25), 6),
      spike([0, 0.45, 0], [0, 0, 0], 0.3, color, 6),
    ],
  },
  heart: {
    color: '#ff3b63',
    parts: (color) => [
      ball([-0.16, 0.45, 0], 0.2, color, 2),
      ball([0.16, 0.45, 0], 0.2, color, 2),
      spike([0, 0.43, 0], [0, 0, 0], 0.33, color, 16),
    ],
  },
  star: {
    color: '#ffd21f',
    parts: (color) => [
      ball([0, 0.4, 0], 0.19, shade(color, 0.2), 1),
      ...[0, 1, 2, 3, 4].map((i) => {
        const turn = (i / 5) * Math.PI * 2;
        return spike([0, 0.4, 0], [Math.sin(turn) * 0.42, 0.4 + Math.cos(turn) * 0.42, 0], 0.15, color, 4);
      }),
    ],
  },
  bomb: {
    color: '#2b2f38',
    parts: (color) => [
      ball([0, 0.4, 0], 0.4, color, 2),
      limb([0.1, 0.74, 0], [0.16, 0.86, 0], 0.11, 0.1, '#6e7480', 8),
      limb([0.16, 0.86, 0], [0.34, 0.96, 0], 0.02, 0.02, WOOD, 5),
      ball([0.36, 0.98, 0], 0.07, '#ff9d2b', 0),
    ],
  },
  flag: {
    color: '#e8453c',
    parts: (color) => [
      limb([-0.45, 0, 0], [-0.45, 2.6, 0], 0.05, 0.04, '#d8dde4', 8),
      ball([-0.45, 2.63, 0], 0.08, '#ffc21a'),
      slab([0.03, 2.25, 0], [0.92, 0.6, 0.04], color),
      slab([0.03, 2.25, 0.01], [0.3, 0.2, 0.04], '#ffffff'),
    ],
  },
  tower: {
    color: '#a7aebb',
    parts: (color) => [
      limb([0, 0, 0], [0, 1.9, 0], 0.72, 0.55, color, 10),
      limb([0, 1.9, 0], [0, 2.25, 0], 0.78, 0.78, shade(color, -0.15), 10),
      spike([0, 2.25, 0], [0, 2.85, 0], 0.72, '#c0453a', 10),
      slab([0, 0.45, 0.66], [0.4, 0.7, 0.1], WOOD),
      limb([0, 1.95, 0.3], [0, 1.95, 1.05], 0.14, 0.12, DARK, 8),
    ],
  },
  cloud: {
    color: '#ffffff',
    parts: (color) => [
      blob([0, 0.7, 0], [1.1, 0.65, 0.8], color),
      blob([-1.1, 0.55, 0.1], [0.75, 0.45, 0.6], shade(color, -0.05)),
      blob([1.1, 0.55, -0.1], [0.75, 0.45, 0.6], shade(color, -0.08)),
      blob([0.4, 1.0, 0], [0.6, 0.45, 0.55], color),
    ],
  },
  carrot: {
    color: '#f7781d',
    parts: (color) => [spike([0, 0.45, 0], [0, 0, 0], 0.19, color, 8), ...leaves([0, 0.42, 0], 0.38, LEAF)],
  },
  tomato: {
    color: '#e2362f',
    parts: (color) => [
      limb([0, 0, 0], [0, 0.85, 0], 0.035, 0.02, LEAF, 5),
      ...leaves([0, 0.3, 0], 0.42, LEAF),
      ball([0.2, 0.42, 0.12], 0.14, color),
      ball([-0.18, 0.55, 0.06], 0.12, shade(color, -0.1)),
      ball([0.03, 0.7, 0.14], 0.11, shade(color, 0.12)),
    ],
  },
  pumpkin: {
    color: '#f08a1d',
    parts: (color) => [
      ...[0, 1, 2, 3, 4, 5].map((i) => {
        const turn = (i / 6) * Math.PI * 2;
        return blob([Math.cos(turn) * 0.2, 0.3, Math.sin(turn) * 0.2], [0.22, 0.3, 0.22], shade(color, (i % 2) * -0.1));
      }),
      limb([0, 0.55, 0], [0.06, 0.74, 0], 0.06, 0.04, '#5b7a2a', 6),
    ],
  },
  wheat: {
    color: '#e8b83a',
    parts: (color) =>
      [-0.25, 0, 0.25].flatMap((x) =>
        [-0.22, 0.2].flatMap((z) => [
          limb([x, 0, z], [x * 1.15, 0.7, z * 1.1], 0.022, 0.016, shade(color, -0.2), 4),
          blob([x * 1.17, 0.83, z * 1.12], [0.07, 0.17, 0.07], color),
        ]),
      ),
  },
  sprout: {
    color: '#5cbf4a',
    parts: (color) => [blob([0, 0.03, 0], [0.22, 0.06, 0.22], SOIL), ...leaves([0, 0.04, 0], 0.3, color)],
  },
  pawn: { color: '#f1e8d6', parts: (color) => [...base(color, 0.62), ball([0, 0.72, 0], 0.16, color, 2)] },
  rook: {
    color: '#f1e8d6',
    parts: (color) => [
      ...base(color, 0.4),
      limb([0, 0.2, 0], [0, 0.78, 0], 0.19, 0.17, color, 14),
      limb([0, 0.78, 0], [0, 0.86, 0], 0.25, 0.25, color, 14),
      ...[0, 1, 2, 3].map((i) => {
        const turn = (i / 4) * Math.PI * 2;
        return slab([Math.cos(turn) * 0.18, 0.93, Math.sin(turn) * 0.18], [0.13, 0.14, 0.13], color);
      }),
    ],
  },
  knight: {
    color: '#f1e8d6',
    parts: (color) => [
      ...base(color, 0.42),
      limb([0, 0.3, -0.04], [0, 0.82, 0.06], 0.18, 0.14, color, 10),
      limb([0, 0.82, 0], [0, 0.74, 0.34], 0.15, 0.09, color, 10),
      spike([-0.07, 0.9, -0.02], [-0.09, 1.12, -0.04], 0.06, color, 4),
      spike([0.07, 0.9, -0.02], [0.09, 1.12, -0.04], 0.06, color, 4),
      slab([0, 0.72, -0.12], [0.07, 0.42, 0.14], shade(color, -0.25)),
    ],
  },
  bishop: {
    color: '#f1e8d6',
    parts: (color) => [...base(color, 0.72), blob([0, 0.92, 0], [0.17, 0.25, 0.17], color, 2), ball([0, 1.2, 0], 0.06, color)],
  },
  queen: {
    color: '#f1e8d6',
    parts: (color) => [
      ...base(color, 0.95),
      limb([0, 0.95, 0], [0, 1.15, 0], 0.09, 0.2, color, 12),
      ...[0, 1, 2, 3, 4, 5].map((i) => {
        const turn = (i / 6) * Math.PI * 2;
        return ball([Math.cos(turn) * 0.18, 1.2, Math.sin(turn) * 0.18], 0.055, color, 0);
      }),
      ball([0, 1.3, 0], 0.09, color),
    ],
  },
  king: {
    color: '#f1e8d6',
    parts: (color) => [
      ...base(color, 1),
      limb([0, 1, 0], [0, 1.22, 0], 0.1, 0.2, color, 12),
      slab([0, 1.38, 0], [0.07, 0.3, 0.07], color),
      slab([0, 1.41, 0], [0.22, 0.07, 0.07], color),
    ],
  },
  disc: {
    color: '#e8453c',
    parts: (color) => [
      limb([0, 0, 0], [0, 0.2, 0], 0.4, 0.4, color, 20),
      limb([0, 0.2, 0], [0, 0.25, 0], 0.3, 0.28, shade(color, 0.22), 20),
      limb([0, 0.25, 0], [0, 0.28, 0], 0.16, 0.16, color, 16),
    ],
  },
};
