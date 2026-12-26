/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the creatures do and what hurting a thing does: walking, fleeing, chasing, falling, and
 * bursting.
 *
 * A creature roams near where it was put, stopping now and then; one that flees runs from the
 * player when near, one that chases comes at the player and bites when it reaches it, and any that
 * is shot at or near runs for a while. It goes around what it cannot walk through (`aim.ts`) and
 * stays on the floor. A creature whose health runs out falls over and lies there; any other thing
 * with health bursts apart and is gone. {@link Life.revive} brings the whole world back, for a new
 * round.
 * @module
 */
import { canStand, type Vector } from './aim';
import type { Entry, Props } from './props';
import { seeded } from './things';
import type { World } from './world';

/** How near the player sends a fleeing creature running, in meters. */
const FLEE_RANGE = 14;
/** How far a shot is heard. */
const HEAR_RANGE = 45;
/** How far from its place a calm creature roams. */
const ROAM = 12;
/** Seconds between a chasing creature's bites. */
const BITE_EVERY = 1.3;

/** What a creature is doing. */
interface Mind {
  home: [number, number];
  /** Radians about y it moves and faces, 0 along +z. */
  heading: number;
  /** Seconds left of walking (positive) or of standing (negative). */
  stroll: number;
  /** Seconds left of running from a scare. */
  scared: number;
  /** Seconds until it can bite again. */
  bite: number;
  /** A knockback's velocity, dying away. */
  pushX: number;
  pushZ: number;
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

  /**
   * @param props The things, creatures among them.
   */
  constructor(props: Props) {
    this.props = props;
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
      mind = {
        home: [entry.thing.at[0], entry.thing.at[2]],
        heading: entry.thing.turn === 0 ? random() * Math.PI * 2 : (entry.thing.turn * Math.PI) / 180,
        stroll: -random() * 2,
        scared: 0,
        bite: 0,
        pushX: 0,
        pushZ: 0,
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
      if (!entry.down) {
        speed = this.think(entry, mind, dt, player, bite);
      }
      mind.pushX *= Math.exp(-dt * 6);
      mind.pushZ *= Math.exp(-dt * 6);
      const vx = Math.sin(mind.heading) * speed + mind.pushX;
      const vz = Math.cos(mind.heading) * speed + mind.pushZ;
      if (Math.abs(vx) + Math.abs(vz) > 0.02) {
        const r = Math.min(entry.thing.size[0], 1.2) / 2;
        const nx = x + vx * dt;
        const nz = z + vz * dt;
        if (canStand(world, nx, nz, r, y)) {
          this.props.move(entry, nx, y, nz, time);
          moved = true;
        } else {
          mind.heading += (mind.random() < 0.5 ? 1 : -1) * (Math.PI * 0.45 + mind.random());
          speed = 0;
        }
      }
      entry.heading = mind.heading;
      entry.root.rotation.y = mind.heading;
      moved = this.props.pose(entry, dt, speed, time) || moved;
    }
    return moved;
  }

  /**
   * Decides where a standing creature heads and how fast.
   *
   * @returns Its speed in m/s.
   */
  private think(entry: Entry, mind: Mind, dt: number, player: Target, bite: (entry: Entry) => void): number {
    const { behavior, pace, size } = entry.thing;
    const dx = player.x - entry.place[0];
    const dz = player.z - entry.place[2];
    const distance = Math.hypot(dx, dz);
    mind.scared = Math.max(0, mind.scared - dt);
    mind.bite = Math.max(0, mind.bite - dt);
    if (behavior === 'chase') {
      if (distance > HEAR_RANGE) {
        return 0;
      }
      mind.heading = Math.atan2(dx, dz);
      if (distance > size[2] / 2 + 0.7) {
        return pace;
      }
      if (mind.bite === 0 && Math.abs(player.y - entry.place[1]) < 2) {
        mind.bite = BITE_EVERY;
        bite(entry);
      }
      return 0;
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
