/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The world's solid shape and the questions the simulation asks of it: how high is the ground
 * here, and does a body fit here.
 *
 * The world is a floor and a list of solid {@link Column}s, each an upright box whose top is flat
 * or rises along one axis (a ramp). A column that stands on the floor's plane is a column of a
 * height field: the simulation stands on the highest top under its footprint, steps onto one no
 * higher than its step limit, and treats a taller one as a wall to slide along. That one function,
 * {@link supportHeight}, answers ground, slopes, steps, platforms, and walls with no physics
 * library, and the base world is made of such columns alone.
 *
 * A column whose bottom is above the floor's plane floats: a platform to walk under and land on.
 * It cannot be a column of the height field, since what is under it is not solid, so it answers
 * by height: it holds up only what reaches its top from above (`reach` in {@link supportHeight}:
 * a top no higher than the feet plus a step), and it stops only a body whose height span meets it
 * ({@link bodyBlocked}) or a head rising into its bottom ({@link ceilingAbove}). A world without
 * floating columns therefore answers exactly as the height field alone would. Outside the floor
 * and the columns there is no ground at all, so walking off an edge falls.
 *
 * The shape is plain data made from the world's things (`things.ts`), read by the simulation for
 * its collisions and by the view for its camera and shadow, so the two cannot disagree. This module
 * imports nothing and touches no page, so the simulation runs under Node.
 * @module
 */

/** The axis and direction a ramp rises toward: `+z` is low at `z0` and high at `z1`. */
export type Rise = '+x' | '-x' | '+z' | '-z';

/** A solid upright box, in meters, whose top is flat or, for a ramp, rises along one axis. */
export interface Column {
  /** The column's extent along x. */
  x0: number;
  x1: number;
  /** The column's extent along z. */
  z0: number;
  z1: number;
  /** The height of its bottom. */
  bottom: number;
  /** The height of its top; a ramp's top at its high end. */
  top: number;
  /** The direction a ramp rises toward, rising from `bottom` to `top`; `null` for a flat top. */
  rises: Rise | null;
  /** Whether it stands on the floor's plane, as a column of the height field; else it floats. */
  standing: boolean;
}

/** The floor's extent: a slab whose top is the ground everything stands on. */
export interface Floor {
  x0: number;
  x1: number;
  z0: number;
  z1: number;
}

/** The world's solid shape. */
export interface World {
  /** The floor, or `null` for none. */
  floor: Floor | null;
  /** The height of the floor's top, the plane standing columns stand on. */
  floorTop: number;
  /** The solid columns. */
  columns: readonly Column[];
  /** Where the player starts and comes back to after a fall: `[x, z]`. */
  spawn: readonly [number, number];
  /** The height below which a falling player is put back at the spawn. */
  killHeight: number;
}

/** How far below the floor's top a player falls before it is put back at the spawn. */
export const FALL_DEPTH = 12;

/** How far a footprint must reach into a column before it counts as standing on it, so touching a wall is not standing on it. */
const OVERLAP = 1e-4;

/**
 * The height of a ramp's top at a point, the point brought inside the ramp first.
 *
 * @param column The ramp.
 * @param rises The direction it rises toward.
 * @param x The point's x.
 * @param z The point's z.
 * @returns The height of the slope there.
 */
function rampHeight(column: Column, rises: Rise, x: number, z: number): number {
  let along: number;
  switch (rises) {
    case '+x':
      along = (x - column.x0) / (column.x1 - column.x0);
      break;
    case '-x':
      along = (column.x1 - x) / (column.x1 - column.x0);
      break;
    case '+z':
      along = (z - column.z0) / (column.z1 - column.z0);
      break;
    case '-z':
      along = (column.z1 - z) / (column.z1 - column.z0);
      break;
  }
  const t = Math.min(1, Math.max(0, along));
  return column.bottom + (column.top - column.bottom) * t;
}

/**
 * The height of a column's top at a footprint: its flat top, or its slope at the footprint's center.
 *
 * @param column The column.
 * @param x The footprint's center x.
 * @param z The footprint's center z.
 * @returns The height.
 */
function topAt(column: Column, x: number, z: number): number {
  return column.rises === null ? column.top : rampHeight(column, column.rises, x, z);
}

/**
 * Whether a square footprint reaches into an extent.
 *
 * @param x0 The extent's lower x.
 * @param x1 The extent's upper x.
 * @param z0 The extent's lower z.
 * @param z1 The extent's upper z.
 * @param x The footprint's center x.
 * @param z The footprint's center z.
 * @param r The footprint's half width.
 * @returns `true` when the two overlap by more than a hair.
 */
function overlaps(x0: number, x1: number, z0: number, z1: number, x: number, z: number, r: number): boolean {
  return x + r > x0 + OVERLAP && x - r < x1 - OVERLAP && z + r > z0 + OVERLAP && z - r < z1 - OVERLAP;
}

/**
 * The height of the highest top under a square footprint.
 *
 * A standing column counts with its top wherever the footprint reaches into it, which is what
 * lets a character stand at a ledge's edge and makes a column too tall to step onto a wall. A ramp
 * counts with the height of its slope at the footprint's center, brought inside the ramp, so a
 * character stands on the slope rather than above it, and a ramp's tall side is still a wall. A
 * floating column counts only where its top is within `reach`, so a platform overhead is not
 * ground.
 *
 * @param world The world.
 * @param x The footprint's center x.
 * @param z The footprint's center z.
 * @param r The footprint's half width; `0` asks about a point.
 * @param reach The highest top a floating column counts with; it counts with none above it.
 * @returns The height, or `-Infinity` where there is nothing to stand on.
 */
export function supportHeight(world: World, x: number, z: number, r: number, reach = Infinity): number {
  const floor = world.floor;
  let height = floor !== null && overlaps(floor.x0, floor.x1, floor.z0, floor.z1, x, z, r) ? world.floorTop : -Infinity;
  for (const column of world.columns) {
    if (!overlaps(column.x0, column.x1, column.z0, column.z1, x, z, r)) {
      continue;
    }
    const top = topAt(column, x, z);
    if (top > height && (column.standing || top <= reach)) {
      height = top;
    }
  }
  return height;
}

/**
 * Whether a body standing in a footprint meets a floating column: one whose height span crosses
 * the body's above the step it can climb.
 *
 * @param world The world.
 * @param x The footprint's center x.
 * @param z The footprint's center z.
 * @param r The footprint's half width.
 * @param low The lowest height the body cannot step over (its feet plus a step).
 * @param high The top of its head.
 * @returns `true` where a floating column is in the way.
 */
export function bodyBlocked(world: World, x: number, z: number, r: number, low: number, high: number): boolean {
  for (const column of world.columns) {
    if (
      !column.standing &&
      column.bottom < high &&
      overlaps(column.x0, column.x1, column.z0, column.z1, x, z, r) &&
      topAt(column, x, z) > low
    ) {
      return true;
    }
  }
  return false;
}

/**
 * The highest top of any column that crosses a body: one in its footprint that reaches above its
 * feet and starts below its head. The floor is never one.
 *
 * This is where a body a column appeared in can be lifted to, and nothing higher: a platform
 * hanging overhead does not cross the body, so it is not where the body goes.
 *
 * @param world The world.
 * @param x The footprint's center x.
 * @param z The footprint's center z.
 * @param r The footprint's half width.
 * @param feet The body's lowest height.
 * @param head The body's highest height.
 * @returns The top's height, or `-Infinity` where no column crosses the body.
 */
export function topAcross(world: World, x: number, z: number, r: number, feet: number, head: number): number {
  let highest = -Infinity;
  for (const column of world.columns) {
    if (column.bottom < head && overlaps(column.x0, column.x1, column.z0, column.z1, x, z, r)) {
      const top = topAt(column, x, z);
      if (top > feet && top > highest) {
        highest = top;
      }
    }
  }
  return highest;
}

/**
 * The lowest bottom of a floating column a head rising from one height to another meets.
 *
 * @param world The world.
 * @param x The footprint's center x.
 * @param z The footprint's center z.
 * @param r The footprint's half width.
 * @param from The head's height before the rise.
 * @param to The head's height after it.
 * @returns The bottom's height, or `Infinity` where nothing is met.
 */
export function ceilingAbove(world: World, x: number, z: number, r: number, from: number, to: number): number {
  let ceiling = Infinity;
  for (const column of world.columns) {
    if (
      !column.standing &&
      column.bottom >= from - OVERLAP &&
      column.bottom < to &&
      column.bottom < ceiling &&
      overlaps(column.x0, column.x1, column.z0, column.z1, x, z, r)
    ) {
      ceiling = column.bottom;
    }
  }
  return ceiling;
}

/**
 * Whether any column is near a point, within a clearance: what keeps the camera out of things.
 *
 * @param world The world.
 * @param x The point's x.
 * @param y The point's height.
 * @param z The point's z.
 * @param clearance How close to a column counts.
 * @returns `true` where a floating column is that close.
 */
export function nearFloating(world: World, x: number, y: number, z: number, clearance: number): boolean {
  return bodyBlocked(world, x, z, clearance, y - clearance, y + clearance);
}
