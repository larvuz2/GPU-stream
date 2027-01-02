/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where a ray meets a box, and where a creature can go: the geometry of aiming and of living,
 * which needs no page and runs under Node.
 * @module
 */
import type { World } from './world';

/** A point or a direction, `[x, y, z]`. */
export type Vector = [number, number, number];

/** Where a ray met something: how far along it, and the way the face met points. */
export interface Meeting {
  distance: number;
  normal: Vector;
}

/**
 * Where a ray first enters an upright box turned about y.
 *
 * @param from The ray's start.
 * @param along Its direction, a unit vector.
 * @param bottom The middle of the box's bottom.
 * @param size Its width, height, and depth.
 * @param turn Its turn about y, in radians.
 * @param reach How far the ray goes.
 * @returns The meeting, or `null` where the ray misses or starts inside.
 */
export function rayBox(
  from: Readonly<Vector>,
  along: Readonly<Vector>,
  bottom: Readonly<Vector>,
  size: Readonly<Vector>,
  turn: number,
  reach: number,
): Meeting | null {
  const cos = Math.cos(turn);
  const sin = Math.sin(turn);
  // The ray in the box's own frame, where the box stands square with its middle over the origin.
  const dx = from[0] - bottom[0];
  const dz = from[2] - bottom[2];
  const origin: Vector = [dx * cos - dz * sin, from[1] - bottom[1] - size[1] / 2, dx * sin + dz * cos];
  const way: Vector = [along[0] * cos - along[2] * sin, along[1], along[0] * sin + along[2] * cos];
  let enter = -Infinity;
  let leave = Infinity;
  let face = 0;
  for (const axis of [0, 1, 2] as const) {
    const half = size[axis] / 2;
    if (Math.abs(way[axis]) < 1e-9) {
      if (Math.abs(origin[axis]) > half) {
        return null;
      }
      continue;
    }
    const near = (-Math.sign(way[axis]) * half - origin[axis]) / way[axis];
    const far = (Math.sign(way[axis]) * half - origin[axis]) / way[axis];
    if (near > enter) {
      enter = near;
      face = axis;
    }
    leave = Math.min(leave, far);
  }
  if (enter > leave || enter < 0 || enter > reach) {
    return null;
  }
  const local: Vector = [0, 0, 0];
  local[face] = -Math.sign(way[face] ?? 0);
  return { distance: enter, normal: [local[0] * cos + local[2] * sin, local[1], -local[0] * sin + local[2] * cos] };
}

/**
 * Whether a creature can stand at a place: on the floor, on ground no more than a step from where
 * it is, and clear of every solid.
 *
 * @param world The world.
 * @param x The place's x.
 * @param z The place's z.
 * @param r The creature's half width.
 * @param y The height it stands at.
 * @returns `true` where it can.
 */
export function canStand(world: World, x: number, z: number, r: number, y: number): boolean {
  const floor = world.floor;
  if (floor !== null && (x - r < floor.x0 || x + r > floor.x1 || z - r < floor.z0 || z + r > floor.z1)) {
    return false;
  }
  return !world.columns.some(
    (column) => x + r > column.x0 && x - r < column.x1 && z + r > column.z0 && z - r < column.z1 && column.top > y + 0.45 && column.bottom < y + 1,
  );
}
