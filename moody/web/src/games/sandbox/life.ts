/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the creatures do and what hurting a thing does: walking, fleeing, chasing, falling, and
 * bursting.
 *
 * A creature a script moves faces the way it goes and walks there, and one given a new `turn` faces it.
 * A creature roams near where it was put, stopping now and then; one that flees runs from the
 * player when near, one that chases comes at the player and bites when it reaches it, and any that
 * is shot at or near runs for a while. A chaser goes round what is solid ({@link Nav}) and knows
 * where the player is only while it sees them: out of sight it goes to where it last saw them and
 * waits there a while before it learns the place again, so hiding works. It goes around what it cannot walk through (`aim.ts`) and
 * stays on the floor. A creature whose health runs out falls over and lies there; any other thing
 * with health bursts apart and is gone. {@link Life.revive} brings the whole world back, for a new
 * round.
 * @module
 */
import { canStand, type Vector } from './aim';
import { sees, walkable, type Nav } from './nav';
import type { Entry, Props } from './props';
import { seeded } from './things';
import type { World } from './world';

/** How near the player sends a fleeing creature running, in meters. */
const FLEE_RANGE = 14;
/** How far a shot is heard. */
const HEAR_RANGE = 45;
/** How far from its place a calm creature roams. */
const ROAM = 12;
/** Seconds a chaser searches before it learns again where an unseen player is. */
const LOST_FOR = 5;
/** How often, in seconds, a chaser looks again and finds its way again. */
const LOOK_EVERY = 0.25;
/** Seconds between a chasing creature's bites. */
const BITE_EVERY = 1.3;

/** What a creature is doing. */
interface Mind {
  home: [number, number];
  /** Radians about y it moves and faces, 0 along +z. */
  heading: number;
  /** The `turn` it was last given, and where it was last left, to tell what a script changed. */
  turn: number;
  x: number;
  z: number;
  /** Seconds left of walking (positive) or of standing (negative). */
  stroll: number;
  /** Seconds left of running from a scare. */
  scared: number;
  /** Seconds until it can bite again. */
  bite: number;
  /** A knockback's velocity, dying away. */
  pushX: number;
  pushZ: number;
  /** A chaser's: where it takes the player to be, whether it sees them, and the next corner to there. */
  known: [number, number] | null;
  seen: boolean;
  corner: [number, number] | null;
  /** Seconds until it looks again, and how long it has waited where the player was. */
  look: number;
  waited: number;
  random: () => number;
}

/** The player, as a creature sees it. */
export interface Target {
  x: number;
  y: number;
  z: number;
}

/** The living things. */
export class Life {
  private readonly minds = new Map<Entry, Mind>();
  private readonly props: Props;

  private readonly nav: Nav;

  /**
   * @param props The things, creatures among them.
   * @param nav The ways a chaser finds.
   */
  constructor(props: Props, nav: Nav) {
    this.props = props;
    this.nav = nav;
  }

  /**
   * A creature's mind, made when it is first asked for.
   *
   * @param entry The creature.
   * @returns Its mind.
   */
  private mind(entry: Entry): Mind {
    let mind = this.minds.get(entry);
    if (mind === undefined) {
      const random = seeded(entry.thing.id);
      const { turn, behavior, at } = entry.thing;
      mind = {
        home: [at[0], at[2]],
        // One standing still faces as it was put, 0 being toward the viewer; a roaming one with no turn any way.
        heading: turn === 0 && behavior !== 'stand' ? random() * Math.PI * 2 : (turn * Math.PI) / 180,
        turn,
        x: at[0],
        z: at[2],
        stroll: -random() * 2,
        scared: 0,
        bite: 0,
        pushX: 0,
        pushZ: 0,
        known: null,
        seen: false,
        corner: null,
        look: 0,
        waited: 0,
        random,
      };
      this.minds.set(entry, mind);
      entry.heading = mind.heading;
    }
    return mind;
  }

  /**
   * Moves every creature and poses it.
   *
   * @param dt Seconds since the last frame.
   * @param time Seconds of game time.
   * @param player Where the player stands.
   * @param world What a creature cannot walk through.
   * @param bite Called when a chasing creature reaches the player.
   * @returns Whether anything moved, for the shadows.
   */
  update(dt: number, time: number, player: Target, world: World, bite: (entry: Entry) => void): boolean {
    let moved = false;
    for (const entry of this.props.entries.values()) {
      if (entry.thing.shape !== 'animal' || entry.hidden) {
        continue;
      }
      const mind = this.mind(entry);
      let speed = 0;
      const [x, y, z] = entry.place;
      if (mind.turn !== entry.thing.turn) {
        mind.turn = entry.thing.turn;
        mind.heading = (mind.turn * Math.PI) / 180;
      }
      // A script's move since the last frame; a jump across the world is a placing, not a walk.
      const gone = Math.hypot(x - mind.x, z - mind.z);
      // One holding a pose or tipped over keeps facing as it does, however it is carried.
      const led = gone > 0.002 && gone < 2 && entry.thing.pose === 'none' && entry.thing.tilt === 0 && entry.thing.lean === 0;
      if (led) {
        mind.heading = Math.atan2(x - mind.x, z - mind.z);
      }
      if (!entry.down && !led) {
        speed = this.think(entry, mind, dt, player, world, bite);
      }
      mind.pushX *= Math.exp(-dt * 6);
      mind.pushZ *= Math.exp(-dt * 6);
      const vx = Math.sin(mind.heading) * speed + mind.pushX;
      const vz = Math.cos(mind.heading) * speed + mind.pushZ;
      if (Math.abs(vx) + Math.abs(vz) > 0.02) {
        const r = Math.min(entry.thing.size[0], 1.2) / 2;
        const nx = x + vx * dt;
        const nz = z + vz * dt;
        // A hunter knows its way, so one that brushes a corner slides along it rather than turning off.
        const slid = entry.thing.behavior === 'chase' ? [[nx, z], [x, nz]] : [];
        const open = [[nx, nz], ...slid].find(([ox = x, oz = z]) => canStand(world, ox, oz, r, y));
        if (open !== undefined) {
          const [ox = x, oz = z] = open;
          this.props.move(entry, ox, y, oz, time);
          moved = true;
        } else {
          mind.heading += (mind.random() < 0.5 ? 1 : -1) * (Math.PI * 0.45 + mind.random());
          speed = 0;
        }
      }
      entry.heading = mind.heading;
      entry.root.rotation.y = mind.heading;
      [mind.x, , mind.z] = entry.place;
      moved = this.props.pose(entry, dt, led ? gone / Math.max(1e-3, dt) : speed, time) || moved;
    }
    return moved;
  }

  /**
   * Decides where a standing creature heads and how fast.
   *
   * @returns Its speed in m/s.
   */
  private think(entry: Entry, mind: Mind, dt: number, player: Target, world: World, bite: (entry: Entry) => void): number {
    const { behavior, pace } = entry.thing;
    const dx = player.x - entry.place[0];
    const dz = player.z - entry.place[2];
    const distance = Math.hypot(dx, dz);
    mind.scared = Math.max(0, mind.scared - dt);
    mind.bite = Math.max(0, mind.bite - dt);
    if (behavior === 'chase') {
      return distance > HEAR_RANGE ? 0 : this.hunt(entry, mind, dt, player, world, bite);
    }
    if (mind.scared > 0 || (behavior === 'flee' && distance < FLEE_RANGE)) {
      // Away from the player, weaving so it is not a straight line out of the sights.
      mind.heading = Math.atan2(-dx, -dz) + Math.sin(mind.scared * 2.3 + entry.thing.id.length) * 0.7;
      return pace * (behavior === 'stand' ? 0.6 : 1);
    }
    if (behavior === 'stand') {
      return 0;
    }
    if (mind.stroll > 0) {
      mind.stroll -= dt;
      if (mind.stroll <= 0) {
        mind.stroll = -(1 + mind.random() * 4);
      }
      return Math.max(0.5, pace * 0.18);
    }
    mind.stroll += dt;
    if (mind.stroll >= 0) {
      mind.stroll = 1.5 + mind.random() * 4;
      const [hx, hz] = mind.home;
      mind.heading =
        Math.hypot(entry.place[0] - hx, entry.place[2] - hz) > ROAM
          ? Math.atan2(hx - entry.place[0], hz - entry.place[2])
          : mind.heading + (mind.random() - 0.5) * 2.4;
    }
    return 0;
  }

  /**
   * Takes a chaser a frame nearer the player, by what it sees and what it remembers.
   *
   * @returns Its speed in m/s.
   */
  private hunt(entry: Entry, mind: Mind, dt: number, player: Target, world: World, bite: (entry: Entry) => void): number {
    const { pace, size } = entry.thing;
    const [x, y, z] = entry.place;
    const r = Math.min(size[0], 1.2) / 2;
    mind.look -= dt;
    if (mind.look <= 0 || mind.known === null) {
      mind.look = LOOK_EVERY;
      mind.seen = sees(world, [x, y + size[1] * 0.8, z], [player.x, player.y + 1.2, player.z]);
      if (mind.seen || mind.known === null || mind.waited > LOST_FOR) {
        mind.known = [player.x, player.z];
        mind.waited = 0;
      }
      const to: Vector = [mind.known[0], y, mind.known[1]];
      // A little wider than it is, so a corner is rounded rather than scraped.
      const [next] = walkable(world, entry.place, to, r + 0.1) ? [to] : this.nav.path(world, entry.place, to, r + 0.1);
      mind.corner = next === undefined ? null : [next[0], next[2]];
    }
    const reach = size[2] / 2 + 0.7;
    const distance = Math.hypot(player.x - x, player.z - z);
    if (mind.seen && distance <= reach) {
      mind.heading = Math.atan2(player.x - x, player.z - z);
      if (mind.bite === 0 && Math.abs(player.y - y) < 2) {
        mind.bite = BITE_EVERY;
        bite(entry);
      }
      return 0;
    }
    const corner = mind.corner;
    const left = corner === null ? 0 : Math.hypot(corner[0] - x, corner[1] - z);
    if (corner === null || left < 0.2) {
      mind.waited += dt;
      mind.look = Math.min(mind.look, 0.05);
      return 0;
    }
    mind.heading = Math.atan2(corner[0] - x, corner[1] - z);
    mind.waited = mind.seen ? 0 : mind.waited + dt * 0.2;
    return Math.min(pace, left / Math.max(1e-3, dt));
  }

  /**
   * Takes health from a thing.
   *
   * @param entry The thing.
   * @param damage How much.
   * @param push The velocity a hit throws it with, `[x, z]`.
   * @returns Whether this took it down.
   */
  hurt(entry: Entry, damage: number, push: readonly [number, number]): boolean {
    if (entry.down || entry.thing.health <= 0) {
      return false;
    }
    entry.health -= damage;
    if (entry.thing.shape === 'animal') {
      const mind = this.mind(entry);
      mind.pushX += push[0];
      mind.pushZ += push[1];
      mind.scared = 4;
      entry.creature?.hit();
    }
    if (entry.health > 1e-9) {
      return false;
    }
    entry.health = 0;
    entry.down = true;
    if (entry.thing.shape !== 'animal') {
      this.props.hide(entry, true);
    }
    return true;
  }

  /**
   * Sends the creatures near a shot running.
   *
   * @param at Where it was fired from.
   */
  alarm(at: Readonly<Vector>): void {
    for (const entry of this.props.entries.values()) {
      if (entry.thing.shape === 'animal' && !entry.down && entry.thing.behavior !== 'chase') {
        if (Math.hypot(entry.place[0] - at[0], entry.place[2] - at[2]) < HEAR_RANGE) {
          const mind = this.mind(entry);
          mind.scared = Math.max(mind.scared, entry.thing.behavior === 'stand' ? 0 : 2.5);
        }
      }
    }
  }

  /** Forgets every mind and puts the world back as the manifest gave it ({@link Props.restore}). */
  revive(): void {
    this.minds.clear();
    this.props.restore();
  }

  /** Forgets the minds of things taken out of the world. */
  prune(): void {
    for (const entry of this.minds.keys()) {
      if (entry.removed) {
        this.minds.delete(entry);
      }
    }
  }
}
