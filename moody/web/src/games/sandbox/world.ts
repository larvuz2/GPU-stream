/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The playground's layout and the one question the simulation asks of it: how high is the ground here.
 *
 * The world is a height field made of solid columns standing on the floor, each with a flat top
 * (a {@link Block}) or a top that rises along one axis (a {@link Ramp}). That shape answers ground,
 * slopes, steps, platforms, and walls with one function, {@link supportHeight}, and no physics
 * library: the simulation stands on the highest top under its footprint, steps onto one no higher
 * than its step limit, and treats a taller one as a wall to slide along. The price is that nothing
 * overhangs, which a walkabout does not miss. Outside the floor there is no ground at all, so
 * walking off an edge falls.
 *
 * The layout is plain data, read by the simulation for its collisions and by the view for what it
 * draws, so the two cannot disagree. This module imports nothing and touches no page, so the
 * simulation runs under Node.
 * @module
 */

/** A solid column standing on the floor with a flat top, in meters. */
export interface Block {
  /** The column's extent along x. */
  x0: number;
  x1: number;
  /** The column's extent along z. */
  z0: number;
  z1: number;
  /** The height of its top. */
  top: number;
  /** Its color as `0xRRGGBB`, for the view. */
  color: number;
}

/** A solid column whose top rises in a straight slope along one axis, in meters. */
export interface Ramp {
  /** The ramp's extent along x. */
  x0: number;
  x1: number;
  /** The ramp's extent along z. */
  z0: number;
  z1: number;
  /** The axis and direction it rises toward: `+z` is low at `z0` and high at `z1`. */
  rises: '+x' | '-x' | '+z' | '-z';
  /** The height of its low end. */
  low: number;
  /** The height of its high end. */
  high: number;
  /** Its color as `0xRRGGBB`, for the view. */
  color: number;
}

/** The whole playground. */
export interface World {
  /** The floor, a block whose top is the ground everything stands on. */
  floor: Block;
  /** The columns standing on it. */
  blocks: readonly Block[];
  /** The slopes standing on it. */
  ramps: readonly Ramp[];
  /** Where the player starts and comes back to after a fall: `[x, z]`, on the floor. */
  spawn: readonly [number, number];
  /** The height below which a falling player is put back at the spawn. */
  killHeight: number;
}

/** The calm colors of the playground, by what they dress. */
const SAGE = 0x9fc7a7;
const SAND = 0xf2d49b;
const CORAL = 0xf1a593;
const LILAC = 0xb8b4e3;
const SKY = 0x95c4e6;
const STONE = 0xd9d4ca;

/**
 * Lays out a flight of steps rising along +z.
 *
 * @param x0 The flight's left edge.
 * @param x1 The flight's right edge.
 * @param z0 Where the first step starts.
 * @param count How many steps.
 * @param rise Each step's height.
 * @param run Each step's depth.
 * @param color The steps' color.
 * @returns One block per step.
 */
function steps(x0: number, x1: number, z0: number, count: number, rise: number, run: number, color: number): Block[] {
  const flight: Block[] = [];
  for (let i = 0; i < count; i += 1) {
    flight.push({ x0, x1, z0: z0 + i * run, z1: z0 + (i + 1) * run, top: (i + 1) * rise, color });
  }
  return flight;
}

/** The playground every Three.js game starts in. */
export const PLAYGROUND: World = {
  floor: { x0: -24, x1: 24, z0: -24, z1: 24, top: 0, color: 0xeae6de },
  blocks: [
    // Steps up to a deck, on the left of the spawn.
    ...steps(-8, -5, 4, 5, 0.25, 0.6, SAND),
    { x0: -8, x1: -5, z0: 7, z1: 10, top: 1.25, color: SAND },
    // The deck the ramp climbs to, on the right.
    { x0: 4, x1: 7.5, z0: 10, z1: 13.5, top: 1.5, color: SKY },
    // Stepping stones, each a jump higher than the last.
    { x0: -1.6, x1: 0.4, z0: 11, z1: 13, top: 0.6, color: CORAL },
    { x0: -2.2, x1: -0.2, z0: 14.6, z1: 16.6, top: 1.2, color: LILAC },
    { x0: 1.2, x1: 3.2, z0: 16.4, z1: 18.4, top: 1.8, color: SAGE },
    { x0: 4.6, x1: 7, z0: 16.8, z1: 19.2, top: 2.4, color: CORAL },
    // A long wall with a corner to slide along.
    { x0: -14, x1: -13.4, z0: -8, z1: 12, top: 2.4, color: STONE },
    { x0: -14, x1: -8, z0: 12, z1: 12.6, top: 2.4, color: STONE },
    // A few low boxes and a tall pillar to run around and hop on.
    { x0: 10, x1: 11.6, z0: -3, z1: -1.4, top: 0.5, color: SAND },
    { x0: 11.2, x1: 13.2, z0: -0.6, z1: 1.4, top: 0.9, color: LILAC },
    { x0: 9, x1: 10, z0: 5, z1: 6, top: 3, color: SAGE },
    { x0: -6, x1: -3.6, z0: -9, z1: -6.6, top: 0.7, color: CORAL },
  ],
  ramps: [{ x0: 4, x1: 7.5, z0: 4, z1: 10, rises: '+z', low: 0, high: 1.5, color: SKY }],
  spawn: [0, 0],
  killHeight: -12,
};

/** How far a footprint must reach into a column before it counts as standing on it, so touching a wall is not standing on it. */
const OVERLAP = 1e-4;

/**
 * The height of a ramp's top at a point, the point brought inside the ramp first.
 *
 * @param ramp The ramp.
 * @param x The point's x.
 * @param z The point's z.
 * @returns The height of the slope there.
 */
function rampHeight(ramp: Ramp, x: number, z: number): number {
  let along: number;
  switch (ramp.rises) {
    case '+x':
      along = (x - ramp.x0) / (ramp.x1 - ramp.x0);
      break;
    case '-x':
      along = (ramp.x1 - x) / (ramp.x1 - ramp.x0);
      break;
    case '+z':
      along = (z - ramp.z0) / (ramp.z1 - ramp.z0);
      break;
    case '-z':
      along = (ramp.z1 - z) / (ramp.z1 - ramp.z0);
      break;
  }
  const t = Math.min(1, Math.max(0, along));
  return ramp.low + (ramp.high - ramp.low) * t;
}

/**
 * Whether a square footprint reaches into a column's extent.
 *
 * @param x0 The column's lower x.
 * @param x1 The column's upper x.
 * @param z0 The column's lower z.
 * @param z1 The column's upper z.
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
 * A block counts with its top wherever the footprint reaches into it, which is what lets a
 * character stand at a ledge's edge and makes a block too tall to step onto a wall. A ramp counts
 * with the height of its slope at the footprint's center, brought inside the ramp, so a character
 * stands on the slope rather than above it, and a ramp's tall side is still a wall.
 *
 * @param world The playground.
 * @param x The footprint's center x.
 * @param z The footprint's center z.
 * @param r The footprint's half width; `0` asks about a point.
 * @returns The height, or `-Infinity` off the floor, where there is nothing to stand on.
 */
export function supportHeight(world: World, x: number, z: number, r: number): number {
  const floor = world.floor;
  let height = overlaps(floor.x0, floor.x1, floor.z0, floor.z1, x, z, r) ? floor.top : -Infinity;
  for (const block of world.blocks) {
    if (block.top > height && overlaps(block.x0, block.x1, block.z0, block.z1, x, z, r)) {
      height = block.top;
    }
  }
  for (const ramp of world.ramps) {
    if (overlaps(ramp.x0, ramp.x1, ramp.z0, ramp.z1, x, z, r)) {
      height = Math.max(height, rampHeight(ramp, x, z));
    }
  }
  return height;
}
