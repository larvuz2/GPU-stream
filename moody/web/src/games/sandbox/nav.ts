/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Finding a way and seeing: what a hunter, a script's `game.path` and `game.sees`, and a
 * playtest's `to` share. It needs no page and runs under Node.
 *
 * A way is searched on a grid over the floor (A*, eight neighbors, never cutting a corner), a cell
 * open where a walker of that size can stand ({@link canStand}), and then pulled straight wherever
 * it can be walked directly, so a walker heads for corners rather than cell middles. Where the goal
 * cannot be stood on or reached, the way ends as near to it as can be. The grid is kept for as long
 * as the world stays the same object, which it does until something solid changes. Sight is a
 * straight line that no solid column crosses; the columns either end stands in do not count, so a
 * solid thing is not hidden from others by itself.
 * @module
 */
import { canStand, type Vector } from './aim';
import type { Column, World } from './world';

/** The grid's finest cell, in meters. */
const CELL = 0.5;
/** The most cells across the grid; a larger floor takes larger cells. */
const ACROSS = 160;
/** How far past everything the grid reaches where there is no floor, in meters. */
const MARGIN = 4;

/** The grid over one world for one walker's size and height. */
interface Grid {
  world: World;
  key: string;
  cell: number;
  x0: number;
  z0: number;
  wide: number;
  deep: number;
  /** 0 not yet asked, 1 open, 2 blocked. */
  open: Uint8Array;
}

/**
 * Whether a walker can go straight from one place to another.
 *
 * @param world The world.
 * @param from The start, `[x, y, z]` of its feet.
 * @param to The end.
 * @param r Half the walker's width.
 * @returns `true` where every step of the line can be stood on.
 */
export function walkable(world: World, from: Readonly<Vector>, to: Readonly<Vector>, r: number): boolean {
  const steps = Math.ceil(Math.hypot(to[0] - from[0], to[2] - from[2]) / (CELL / 2));
  for (let i = 1; i <= steps; i += 1) {
    const share = i / steps;
    if (!canStand(world, from[0] + (to[0] - from[0]) * share, from[2] + (to[2] - from[2]) * share, r, from[1])) {
      return false;
    }
  }
  return true;
}

/**
 * Whether the straight line between two points passes through a column.
 *
 * @param column The column.
 * @param from One end.
 * @param to The other.
 * @returns `true` where it does, the columns holding an end aside.
 */
function crosses(column: Column, from: Readonly<Vector>, to: Readonly<Vector>): boolean {
  const low: Vector = [column.x0, column.bottom, column.z0];
  const high: Vector = [column.x1, column.top, column.z1];
  if ([from, to].some((end) => end.every((value, axis) => value >= (low[axis] ?? 0) - 0.05 && value <= (high[axis] ?? 0) + 0.05))) {
    return false;
  }
  let enter = 0;
  let leave = 1;
  for (let axis = 0; axis < 3; axis += 1) {
    const start = from[axis] ?? 0;
    const along = (to[axis] ?? 0) - start;
    const min = low[axis] ?? 0;
    const max = high[axis] ?? 0;
    if (Math.abs(along) < 1e-9) {
      if (start < min || start > max) {
        return false;
      }
      continue;
    }
    const a = (min - start) / along;
    const b = (max - start) / along;
    enter = Math.max(enter, Math.min(a, b));
    leave = Math.min(leave, Math.max(a, b));
    if (enter > leave) {
      return false;
    }
  }
  return true;
}

/**
 * Whether one point can be seen from another.
 *
 * @param world The world.
 * @param from The eye, `[x, y, z]`.
 * @param to What it looks at.
 * @returns `true` where no column is between.
 */
export function sees(world: World, from: Readonly<Vector>, to: Readonly<Vector>): boolean {
  return !world.columns.some((column) => column.rises === null && crosses(column, from, to));
}

/** A binary heap of cells by their guessed cost. */
class Queue {
  private readonly cells: number[] = [];
  private readonly costs: number[] = [];

  get size(): number {
    return this.cells.length;
  }

  push(cell: number, cost: number): void {
    let i = this.cells.length;
    while (i > 0) {
      const above = (i - 1) >> 1;
      const other = this.costs[above] ?? 0;
      if (other <= cost) {
        break;
      }
      this.cells[i] = this.cells[above] ?? 0;
      this.costs[i] = other;
      i = above;
    }
    this.cells[i] = cell;
    this.costs[i] = cost;
  }

  pop(): number {
    const first = this.cells[0] ?? 0;
    const cell = this.cells.pop() ?? 0;
    const cost = this.costs.pop() ?? 0;
    const length = this.cells.length;
    if (length > 0) {
      let i = 0;
      for (;;) {
        let next = 2 * i + 1;
        if (next >= length) {
          break;
        }
        if (next + 1 < length && (this.costs[next + 1] ?? 0) < (this.costs[next] ?? 0)) {
          next += 1;
        }
        if ((this.costs[next] ?? 0) >= cost) {
          break;
        }
        this.cells[i] = this.cells[next] ?? 0;
        this.costs[i] = this.costs[next] ?? 0;
        i = next;
      }
      this.cells[i] = cell;
      this.costs[i] = cost;
    }
    return first;
  }
}

/** Ways over worlds. */
export class Nav {
  private grid: Grid | null = null;

  /**
   * The way a walker takes from one place to another, round what is solid.
   *
   * @param world The world.
   * @param from Where its feet are.
   * @param to Where it is going.
   * @param r Half its width.
   * @returns The corners to walk to in turn, at `from`'s height, the last one `to` or as near it as
   *   can be walked; empty where the walker cannot move at all.
   */
  path(world: World, from: Readonly<Vector>, to: Readonly<Vector>, r: number): Vector[] {
    const [fx, y, fz] = from;
    const goal: Vector = [to[0], y, to[2]];
    if (walkable(world, from, goal, r)) {
      return [goal];
    }
    const grid = this.lay(world, from, to, r, y);
    const { cell, x0, z0, wide, deep } = grid;
    const index = (x: number, z: number): number =>
      Math.max(0, Math.min(deep - 1, Math.floor((z - z0) / cell))) * wide + Math.max(0, Math.min(wide - 1, Math.floor((x - x0) / cell)));
    const middle = (at: number): Vector => [x0 + ((at % wide) + 0.5) * cell, y, z0 + (Math.floor(at / wide) + 0.5) * cell];
    const open = (at: number): boolean => {
      let known = grid.open[at] ?? 0;
      if (known === 0) {
        const [x, , z] = middle(at);
        known = canStand(world, x, z, r, y) ? 1 : 2;
        grid.open[at] = known;
      }
      return known === 1;
    };
    const start = index(fx, fz);
    const end = index(to[0], to[2]);
    const left = (at: number): number => {
      const [x, , z] = middle(at);
      return Math.hypot(x - to[0], z - to[2]) / cell;
    };
    const came = new Int32Array(wide * deep).fill(-1);
    const spent = new Float32Array(wide * deep).fill(Infinity);
    const done = new Uint8Array(wide * deep);
    const queue = new Queue();
    spent[start] = 0;
    queue.push(start, left(start));
    let nearest = start;
    while (queue.size > 0) {
      const at = queue.pop();
      if (done[at] === 1) {
        continue;
      }
      done[at] = 1;
      if (left(at) < left(nearest)) {
        nearest = at;
      }
      if (at === end) {
        break;
      }
      const column = at % wide;
      const row = Math.floor(at / wide);
      for (let dz = -1; dz <= 1; dz += 1) {
        for (let dx = -1; dx <= 1; dx += 1) {
          const cx = column + dx;
          const cz = row + dz;
          if ((dx === 0 && dz === 0) || cx < 0 || cz < 0 || cx >= wide || cz >= deep) {
            continue;
          }
          const next = cz * wide + cx;
          if (done[next] === 1 || !open(next) || (dx !== 0 && dz !== 0 && !(open(row * wide + cx) && open(cz * wide + column)))) {
            continue;
          }
          const cost = (spent[at] ?? 0) + (dx !== 0 && dz !== 0 ? Math.SQRT2 : 1);
          if (cost < (spent[next] ?? 0)) {
            spent[next] = cost;
            came[next] = at;
            queue.push(next, cost + left(next));
          }
        }
      }
    }
    const cells: Vector[] = [];
    for (let at = nearest; at !== start && at >= 0; at = came[at] ?? -1) {
      cells.push(middle(at));
    }
    cells.reverse();
    if (nearest === end && canStand(world, to[0], to[2], r, y)) {
      cells.push(goal);
    }
    // Pulled straight: from each corner on to the farthest place still walked to directly.
    const way: Vector[] = [];
    let here: Readonly<Vector> = from;
    for (let i = 0; i < cells.length; ) {
      let far = i;
      while (far + 1 < cells.length && walkable(world, here, cells[far + 1] ?? goal, r)) {
        far += 1;
      }
      here = cells[far] ?? goal;
      way.push([...here]);
      i = far + 1;
    }
    return way;
  }

  /** The grid for a search, kept while the world, the walker's size, and its height are the same. */
  private lay(world: World, from: Readonly<Vector>, to: Readonly<Vector>, r: number, y: number): Grid {
    const floor = world.floor;
    let x0 = floor?.x0 ?? Math.min(from[0], to[0]);
    let x1 = floor?.x1 ?? Math.max(from[0], to[0]);
    let z0 = floor?.z0 ?? Math.min(from[2], to[2]);
    let z1 = floor?.z1 ?? Math.max(from[2], to[2]);
    if (floor === null) {
      for (const column of world.columns) {
        x0 = Math.min(x0, column.x0);
        x1 = Math.max(x1, column.x1);
        z0 = Math.min(z0, column.z0);
        z1 = Math.max(z1, column.z1);
      }
      x0 -= MARGIN;
      x1 += MARGIN;
      z0 -= MARGIN;
      z1 += MARGIN;
    }
    const cell = Math.max(CELL, Math.max(x1 - x0, z1 - z0) / ACROSS);
    const key = [x0, x1, z0, z1, r.toFixed(2), Math.round(y * 2)].join();
    if (this.grid?.world === world && this.grid.key === key) {
      return this.grid;
    }
    const wide = Math.max(1, Math.ceil((x1 - x0) / cell));
    const deep = Math.max(1, Math.ceil((z1 - z0) / cell));
    this.grid = { world, key, cell, x0, z0, wide, deep, open: new Uint8Array(wide * deep) };
    return this.grid;
  }
}
