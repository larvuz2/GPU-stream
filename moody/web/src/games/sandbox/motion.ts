/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Motion a script asks for once and the game carries out, on the game's clock: a thing flung at a
 * velocity (a shot, a falling piece, a thrown seed), slid to a place (a card, a chess man, a
 * tile), walked along a path (an enemy wave, a patrol, a race's other cars), or rolled over the
 * ground as a ball; and the meetings between things, told by their ids' prefixes, each pair once
 * while it lasts.
 *
 * A rolled thing stays a ball until something else moves it or the round ends: it slows by its
 * friction, bounces off every solid thing that stands at its height (a box by its turned footprint,
 * a round shape as a circle), and knocks into other balls, which take their share of its speed, so
 * one given no speed at all waits to be hit. It rolls level and in steps of at most half its
 * radius, so a fast one does not pass through a wall.
 *
 * All of it belongs to the script that asked and ends with it.
 * @module
 */
import type { Entry, Props } from './props';
import { columnOf, columnsOf, FLOOR_TOP } from './things';

type Point = readonly [number, number, number];

/** A thing under way. */
interface Moving {
  owner: string;
  entry: Entry;
  /** Advances it; `true` once it is finished. */
  step: (dt: number) => boolean;
  done: (() => void) | null;
}

/** A place a rolling ball can go into: its middle and radius, asked afresh, so it may move. */
export type Hole = () => { x: number; z: number; radius: number };

/** How a thing rolls. */
export interface Rolling {
  /** `[x, z]` in m/s. */
  velocity: readonly [number, number];
  /** m/s of speed lost each second. */
  friction: number;
  /** The share of speed kept off a wall or another ball, 0 to 1. */
  bounce: number;
  /** The places it can go into. */
  into: readonly Hole[];
  /** Called once as it comes to rest, with `null`, or goes into a place, with that place's index. */
  done: ((into: number | null) => void) | null;
  /** Called as it bounces off a thing. */
  hit: ((thing: Entry) => void) | null;
}

/** A ball, rolling or waiting to be knocked. */
interface Ball {
  owner: string;
  entry: Entry;
  vx: number;
  vz: number;
  radius: number;
  roll: Rolling;
  /** Whether `done` is still owed for this roll. */
  owed: boolean;
}

/** Under this speed, in m/s, a ball is at rest. */
const REST = 0.15;
/** The most steps a ball takes in a frame. */
const SUBSTEPS = 16;

/** How a thing is turned and tipped, in degrees. */
export interface Angles {
  turn: number;
  tilt: number;
  lean: number;
}

/** Keeps every motion of the game's things. */
export class Motions {
  private readonly moving = new Map<Entry, Moving>();
  private readonly balls = new Map<Entry, Ball>();
  private readonly props: Props;
  private readonly time: () => number;

  /**
   * @param props The things.
   * @param time Seconds of game time.
   */
  constructor(props: Props, time: () => number) {
    this.props = props;
    this.time = time;
  }

  /** Whether a thing is under way. */
  busy(entry: Entry): boolean {
    const ball = this.balls.get(entry);
    return this.moving.has(entry) || (ball !== undefined && (ball.vx !== 0 || ball.vz !== 0));
  }

  /** Stops a thing where it is. */
  stop(entry: Entry): void {
    this.moving.delete(entry);
    this.balls.delete(entry);
  }

  /** Puts a thing at a place. */
  private put(entry: Entry, x: number, y: number, z: number): void {
    this.props.move(entry, x, y, z, this.time());
  }

  /**
   * Rolls a thing as a ball, in place of any other motion of it.
   *
   * @param owner The script.
   * @param entry The thing, whose width or depth is the ball's.
   * @param roll How it rolls.
   */
  roll(owner: string, entry: Entry, roll: Rolling): void {
    this.moving.delete(entry);
    const [vx, vz] = roll.velocity;
    this.balls.set(entry, { owner, entry, vx, vz, radius: Math.max(0.05, Math.max(entry.thing.size[0], entry.thing.size[2]) / 2), roll, owed: vx !== 0 || vz !== 0 });
  }

  /**
   * Flings a thing: it flies at a velocity, falling under a gravity, and after some seconds is
   * finished. It faces the way it flies.
   *
   * @param owner The script.
   * @param entry The thing.
   * @param velocity `[x, y, z]` in m/s.
   * @param seconds How long it flies.
   * @param gravity m/s² pulling it down.
   * @param done What to do as it ends, by default removing it.
   */
  fling(owner: string, entry: Entry, velocity: Point, seconds: number, gravity: number, done: (() => void) | null): void {
    this.balls.delete(entry);
    const [vx, rise, vz] = velocity;
    let vy = rise;
    let left = seconds;
    this.moving.set(entry, {
      owner,
      entry,
      done: done ?? (() => {
        this.props.remove(entry);
      }),
      step: (dt) => {
        const [x, y, z] = entry.place;
        vy -= gravity * dt;
        this.put(entry, x + vx * dt, y + vy * dt, z + vz * dt);
        left -= dt;
        return left <= 0;
      },
    });
  }

  /**
   * Slides a thing to a place over some seconds, eased.
   *
   * @param owner The script.
   * @param entry The thing.
   * @param to The place.
   * @param seconds How long it takes.
   * @param hop How high it lifts on the way.
   * @param done What to do as it arrives.
   * @param angles The `turn`, `tilt`, and `lean` it goes to on the way, where they change.
   */
  slide(owner: string, entry: Entry, to: Point, seconds: number, hop: number, done: (() => void) | null, angles: Partial<Angles> = {}): void {
    this.balls.delete(entry);
    const from: Point = [...entry.place];
    const { turn, tilt, lean } = entry.thing;
    let spent = 0;
    this.moving.set(entry, {
      owner,
      entry,
      done,
      step: (dt) => {
        spent += dt;
        const share = Math.min(1, spent / Math.max(1e-3, seconds));
        const eased = share * share * (3 - 2 * share);
        if (Object.keys(angles).length > 0) {
          const towards = (start: number, end: number = start): number => start + (end - start) * eased;
          this.props.orient(entry, { turn: towards(turn, angles.turn), tilt: towards(tilt, angles.tilt), lean: towards(lean, angles.lean) }, this.time());
        }
        this.put(
          entry,
          from[0] + (to[0] - from[0]) * eased,
          from[1] + (to[1] - from[1]) * eased + Math.sin(share * Math.PI) * hop,
          from[2] + (to[2] - from[2]) * eased,
        );
        return share >= 1;
      },
    });
  }

  /**
   * Walks a thing along a path at a speed, facing where it goes.
   *
   * @param owner The script.
   * @param entry The thing.
   * @param points The places, in order.
   * @param speed m/s.
   * @param loop Whether it goes round again.
   * @param done What to do at the path's end.
   */
  follow(owner: string, entry: Entry, points: readonly Point[], speed: number, loop: boolean, done: (() => void) | null): void {
    this.balls.delete(entry);
    let next = 0;
    this.moving.set(entry, {
      owner,
      entry,
      done,
      step: (dt) => {
        let go = speed * dt;
        let [x, y, z] = entry.place;
        let turns = 0;
        while (go > 0 && turns <= points.length) {
          const point = points[next];
          if (point === undefined) {
            return true;
          }
          const dx = point[0] - x;
          const dy = point[1] - y;
          const dz = point[2] - z;
          const far = Math.hypot(dx, dy, dz);
          if (far <= go) {
            [x, y, z] = point;
            go -= far;
            turns += 1;
            next += 1;
            if (next >= points.length && loop) {
              next = 0;
            }
          } else {
            x += (dx / far) * go;
            y += (dy / far) * go;
            z += (dz / far) * go;
            go = 0;
          }
        }
        this.put(entry, x, y, z);
        return next >= points.length;
      },
    });
  }

  /**
   * Advances every motion.
   *
   * @param dt Seconds.
   * @param run Runs a finished motion's callback for its script.
   * @param spawn Where the player starts, which scattered scenery keeps clear of.
   */
  step(dt: number, run: (owner: string, done: () => void) => void, spawn: readonly [number, number] = [0, 0]): void {
    this.rollAll(dt, run, spawn);
    for (const moving of [...this.moving.values()]) {
      if (this.moving.get(moving.entry) !== moving) {
        continue;
      }
      if (moving.entry.removed) {
        this.moving.delete(moving.entry);
      } else if (moving.step(dt)) {
        this.moving.delete(moving.entry);
        if (moving.done !== null) {
          run(moving.owner, moving.done);
        }
      }
    }
  }

  /** Moves every ball that has speed. */
  private rollAll(dt: number, run: (owner: string, done: () => void) => void, spawn: readonly [number, number]): void {
    for (const ball of [...this.balls.values()]) {
      if (this.balls.get(ball.entry) !== ball) {
        continue;
      }
      if (ball.entry.removed) {
        this.balls.delete(ball.entry);
        continue;
      }
      const speed = Math.hypot(ball.vx, ball.vz);
      if (speed > 0) {
        this.advance(ball, Math.min(SUBSTEPS, Math.ceil((speed * dt) / (ball.radius / 2))), dt, run, spawn);
        const now = Math.hypot(ball.vx, ball.vz);
        const slowed = Math.max(0, now - ball.roll.friction * dt);
        const keep = slowed < REST ? 0 : slowed / now;
        ball.vx *= keep;
        ball.vz *= keep;
      }
      if (ball.owed && ball.vx === 0 && ball.vz === 0) {
        this.finish(ball, null, run);
      }
    }
  }

  /** Tells a ball's script how its roll ended. */
  private finish(ball: Ball, into: number | null, run: (owner: string, done: () => void) => void): void {
    ball.owed = false;
    const { done } = ball.roll;
    if (done !== null) {
      run(ball.owner, () => {
        done(into);
      });
    }
  }

  /** Moves one ball through a frame in steps, bouncing it and dropping it into a place. */
  private advance(ball: Ball, steps: number, dt: number, run: (owner: string, done: () => void) => void, spawn: readonly [number, number]): void {
    const { entry, radius } = ball;
    const struck = new Set<Entry>();
    for (let step = 0; step < steps; step += 1) {
      let [x, , z] = entry.place;
      const [, y] = entry.place;
      x += (ball.vx * dt) / steps;
      z += (ball.vz * dt) / steps;
      /** Pushes the ball out along a normal and turns back the speed that went against it. */
      const bounce = (nx: number, nz: number, depth: number, off: Entry): void => {
        x += nx * depth;
        z += nz * depth;
        const against = ball.vx * nx + ball.vz * nz;
        if (against < 0) {
          ball.vx -= (1 + ball.roll.bounce) * against * nx;
          ball.vz -= (1 + ball.roll.bounce) * against * nz;
          struck.add(off);
        }
      };
      for (const other of this.props.entries.values()) {
        const { thing } = other;
        if (other === entry || other.hidden || !thing.solid || this.balls.has(other)) {
          continue;
        }
        const place = this.props.placeOf(other);
        const round = thing.shape === 'cylinder' || thing.shape === 'sphere' || thing.shape === 'cone' || thing.shape === 'animal';
        const boxes = thing.shape === 'scenery' ? columnsOf(thing, place, spawn) : [columnOf(thing, ...place, FLOOR_TOP)];
        for (const box of boxes) {
          if (box.bottom >= y + radius * 2 || box.top <= y + 0.05) {
            continue;
          }
          if (round) {
            const dx = x - place[0];
            const dz = z - place[2];
            const apart = Math.hypot(dx, dz);
            const reach = radius + Math.max(thing.size[0], thing.size[2]) / 2;
            if (apart < reach && apart > 0) {
              bounce(dx / apart, dz / apart, reach - apart, other);
            }
            continue;
          }
          // In the box's own frame, so a wall turned at an angle is met along its face.
          const turned = thing.shape !== 'scenery';
          const angle = turned ? (thing.turn * Math.PI) / 180 : 0;
          const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
          const [mx, mz] = [(box.x0 + box.x1) / 2, (box.z0 + box.z1) / 2];
          const [halfX, halfZ] = turned ? [thing.size[0] / 2, thing.size[2] / 2] : [(box.x1 - box.x0) / 2, (box.z1 - box.z0) / 2];
          const lx = (x - mx) * cos - (z - mz) * sin;
          const lz = (x - mx) * sin + (z - mz) * cos;
          let nx = lx - Math.max(-halfX, Math.min(halfX, lx));
          let nz = lz - Math.max(-halfZ, Math.min(halfZ, lz));
          let apart = Math.hypot(nx, nz);
          let depth = radius - apart;
          if (apart === 0) {
            // Its middle is inside: out by the nearer face.
            const outX = halfX - Math.abs(lx);
            const outZ = halfZ - Math.abs(lz);
            [nx, nz] = outX < outZ ? [Math.sign(lx) || 1, 0] : [0, Math.sign(lz) || 1];
            apart = 1;
            depth = Math.min(outX, outZ) + radius;
          }
          if (depth > 0) {
            bounce((nx * cos + nz * sin) / apart, (nz * cos - nx * sin) / apart, depth, other);
          }
        }
      }
      for (const other of this.balls.values()) {
        if (other === ball || other.entry.removed || other.entry.hidden || Math.abs(other.entry.place[1] - y) > radius + other.radius) {
          continue;
        }
        const [ox, oy, oz] = other.entry.place;
        const apart = Math.hypot(x - ox, z - oz);
        const depth = radius + other.radius - apart;
        if (depth <= 0 || apart === 0) {
          continue;
        }
        const [nx, nz] = [(x - ox) / apart, (z - oz) / apart];
        x += (nx * depth) / 2;
        z += (nz * depth) / 2;
        this.put(other.entry, ox - (nx * depth) / 2, oy, oz - (nz * depth) / 2);
        const against = (ball.vx - other.vx) * nx + (ball.vz - other.vz) * nz;
        if (against < 0) {
          // Two balls of one weight trade the speed they close with.
          const share = ((1 + ball.roll.bounce) / 2) * against;
          ball.vx -= share * nx;
          ball.vz -= share * nz;
          other.vx += share * nx;
          other.vz += share * nz;
          other.owed = true;
          struck.add(other.entry);
        }
      }
      this.put(entry, x, y, z);
      const index = ball.roll.into.findIndex((hole) => {
        const at = hole();
        return Math.hypot(x - at.x, z - at.z) < at.radius;
      });
      const found = ball.roll.into[index];
      if (found !== undefined) {
        const at = found();
        this.put(entry, at.x, y, at.z);
        ball.vx = 0;
        ball.vz = 0;
        this.finish(ball, index, run);
        break;
      }
    }
    const { hit } = ball.roll;
    for (const thing of hit === null ? [] : struck) {
      run(ball.owner, () => {
        hit?.(thing);
      });
    }
  }

  /**
   * Ends a script's motions.
   *
   * @param owner The script.
   */
  removeOwned(owner: string): void {
    for (const [entry, ball] of this.balls) {
      if (ball.owner === owner) {
        this.balls.delete(entry);
      }
    }
    for (const [entry, moving] of this.moving) {
      if (moving.owner === owner) {
        this.moving.delete(entry);
      }
    }
  }

  /** Ends every motion. */
  clear(): void {
    this.moving.clear();
    this.balls.clear();
  }
}

/** A box in space, its middle and half sizes. */
export interface Reach {
  x: number;
  y: number;
  z: number;
  halfX: number;
  halfY: number;
  halfZ: number;
}

/**
 * Whether two boxes overlap, edges alone not counting.
 *
 * @param a One.
 * @param b The other.
 * @returns `true` where they meet.
 */
export function meet(a: Reach, b: Reach): boolean {
  return Math.abs(a.x - b.x) < a.halfX + b.halfX && Math.abs(a.y - b.y) < a.halfY + b.halfY && Math.abs(a.z - b.z) < a.halfZ + b.halfZ;
}
