/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `cast` action: a rod, a line, and a float, made of the game's own gauge (`meter.ts`).
 *
 * Holding the button charges the throw and letting go casts that far along the aim. A float that
 * lands on water draws the nearest thing with health in it, a fish, which swims over and bites; a
 * press in time hooks it, and reeling is a `tug`: hold to pull, let go before the line snaps. A
 * landed fish counts toward the goal (`Arms.landed`) and is taken out of the water. Fish swim
 * small circles about their places while they wait. What a playtest does with the button is
 * {@link Angler.ideal}.
 * @module
 */
import { BufferGeometry, Line, LineBasicMaterial, Mesh, MeshLambertMaterial, SphereGeometry, Vector3, type Scene } from 'three';
import type { Arms, Trigger } from './action';
import type { Effects } from './effects';
import { Meter } from './meter';
import type { Entry, Props } from './props';
import type { Sounds } from './sounds';
import type { Screen } from './ui';

/** The shortest throw, in meters. */
const SHORT = 3;
/** How high the float arcs, in meters, and how long it flies, in seconds. */
const ARC = 2;
const FLIGHT = 0.6;
/** How far a fish notices the float, in meters. */
const LURE = 12;
/** How long a bite waits for the press, in seconds. */
const BITE = 1.4;
/** How fast a fish swims to the float, in m/s. */
const SWIM = 4;

type Stage = 'ready' | 'charging' | 'flying' | 'waiting' | 'coming' | 'biting' | 'reeling';

/** The rod's line and what is on it. */
export class Angler {
  stage: Stage = 'ready';
  private readonly float: Mesh;
  private readonly line: Line;
  private age = 0;
  private fish: Entry | null = null;
  private readonly from = new Vector3();
  private readonly to = new Vector3();
  private readonly homes = new Map<Entry, { x: number; y: number; z: number; phase: number }>();
  private readonly props: Props;
  private readonly arms: Arms;
  private readonly screen: Screen;
  private readonly sounds: Sounds;
  private readonly effects: Effects;

  /**
   * @param scene Where the line is drawn.
   * @param props The things, fish and water among them.
   * @param arms The action, which counts what is landed.
   * @param screen Where the gauges show.
   * @param sounds The sounds.
   * @param effects The splashes.
   */
  constructor(scene: Scene, props: Props, arms: Arms, screen: Screen, sounds: Sounds, effects: Effects) {
    this.props = props;
    this.arms = arms;
    this.screen = screen;
    this.sounds = sounds;
    this.effects = effects;
    const float = new Mesh(new SphereGeometry(0.16, 10, 8), new MeshLambertMaterial({ color: '#ff3b30', emissive: '#551111' }));
    this.float = float;
    const geometry = new BufferGeometry().setFromPoints([new Vector3(), new Vector3()]);
    this.line = new Line(geometry, new LineBasicMaterial({ color: '#f2f2f2', transparent: true, opacity: 0.8 }));
    this.line.frustumCulled = false;
    this.float.visible = false;
    this.line.visible = false;
    scene.add(this.float, this.line);
  }

  /** Puts the rod away: the float comes in and a new round forgets the fish. */
  reset(): void {
    this.retrieve();
    this.homes.clear();
  }

  /** Where the float is, or `null` while it is in. */
  get spot(): [number, number, number] | null {
    return this.float.visible ? [this.float.position.x, this.float.position.y, this.float.position.z] : null;
  }

  private retrieve(): void {
    this.stage = 'ready';
    this.fish = null;
    this.float.visible = false;
    this.line.visible = false;
    this.screen.dropGauge('cast');
  }

  /** The water a point lies over, or `null`. */
  private water(x: number, z: number): Entry | null {
    for (const entry of this.props.entries.values()) {
      const { thing } = entry;
      if (thing.shape !== 'water' || entry.hidden) {
        continue;
      }
      const [wx, , wz] = this.props.placeOf(entry);
      const turned = Math.abs(Math.round(thing.turn / 90)) % 2 === 1;
      const halfX = (turned ? thing.size[2] : thing.size[0]) / 2;
      const halfZ = (turned ? thing.size[0] : thing.size[2]) / 2;
      if (Math.abs(x - wx) <= halfX && Math.abs(z - wz) <= halfZ) {
        return entry;
      }
    }
    return null;
  }

  /** Whether the game has water drawn at all; without any, the ground is fished. */
  private anyWater(): boolean {
    return [...this.props.entries.values()].some((entry) => entry.thing.shape === 'water' && !entry.hidden);
  }

  /** The nearest fish still free, to a point, within reach of the float. */
  nearest(x: number, z: number, reach = LURE): Entry | null {
    let best: Entry | null = null;
    let near = reach;
    for (const entry of this.arms.targets()) {
      const [fx, , fz] = this.props.placeOf(entry);
      const far = Math.hypot(fx - x, fz - z);
      if (!entry.down && !entry.hidden && far < near) {
        best = entry;
        near = far;
      }
    }
    return best;
  }

  /** How full the throw must be to reach a distance. */
  private power(distance: number): number {
    return Math.max(0, Math.min(1, (distance - SHORT) / Math.max(1, this.arms.play.range - SHORT)));
  }

  /**
   * What a good angler does with the button now.
   *
   * @param distance How far the nearest fish is.
   * @returns Whether to hold, and whether to press.
   */
  ideal(distance: number): { held: boolean; pressed: boolean } {
    switch (this.stage) {
      case 'ready':
        return { held: true, pressed: true };
      case 'charging':
        return { held: (this.screen.meterOf('cast')?.value ?? 1) < this.power(distance), pressed: false };
      case 'biting':
        return { held: true, pressed: true };
      case 'reeling':
        return this.screen.meterOf('cast')?.ideal() ?? { held: false, pressed: false };
      default:
        return { held: false, pressed: false };
    }
  }

  /**
   * Moves the rod's play on.
   *
   * @param dt Seconds.
   * @param time Seconds of game time.
   * @param trigger The action's button.
   * @param tip Where the rod's tip is.
   * @param along The level direction of the throw, `[x, z]`, of length 1.
   */
  update(dt: number, time: number, trigger: Trigger, tip: Vector3, along: readonly [number, number]): void {
    const { play } = this.arms;
    if (play.action !== 'cast') {
      if (this.stage !== 'ready') {
        this.reset();
      }
      return;
    }
    this.swim(time);
    if (this.arms.won) {
      this.retrieve();
      return;
    }
    this.age += dt;
    switch (this.stage) {
      case 'ready':
        if (trigger.pressed) {
          this.screen.gauge('', 'cast', this.arms.play.kit.charge, new Meter({ kind: 'charge', zone: [0.85, 1], speed: 0.8, seconds: 1 }));
          this.stage = 'charging';
        }
        break;
      case 'charging': {
        const result = this.screen.meterOf('cast')?.step(dt, trigger.held, trigger.pressed) ?? null;
        if (result !== null) {
          this.screen.dropGauge('cast');
          const distance = SHORT + result.value * Math.max(0, play.range - SHORT);
          this.from.copy(tip);
          this.to.set(tip.x + along[0] * distance, 0.1, tip.z + along[1] * distance);
          this.sounds.play('cast');
          this.stage = 'flying';
          this.age = 0;
          this.float.visible = true;
          this.line.visible = true;
        }
        break;
      }
      case 'flying': {
        const share = Math.min(1, this.age / FLIGHT);
        this.float.position.lerpVectors(this.from, this.to, share);
        this.float.position.y += Math.sin(share * Math.PI) * ARC;
        if (share >= 1) {
          this.effects.burst([this.to.x, 0.15, this.to.z], { color: play.blood, count: 14, speed: 2, size: 0.07 });
          this.stage = 'waiting';
          this.age = 0;
          if (this.anyWater() && this.water(this.to.x, this.to.z) === null) {
            this.arms.banner(this.arms.play.kit.intoWater, 1.5);
            this.retrieve();
          }
        }
        break;
      }
      case 'waiting':
        this.float.position.y = 0.1 + Math.sin(time * 4) * 0.03;
        if (trigger.pressed) {
          this.retrieve();
        } else if (this.age > 1) {
          this.fish = this.nearest(this.to.x, this.to.z);
          if (this.fish !== null) {
            this.stage = 'coming';
          } else if (this.age > 4) {
            this.arms.banner(this.arms.play.kit.nothing, 1.5);
            this.retrieve();
          }
        }
        break;
      case 'coming':
      case 'biting':
      case 'reeling':
        this.hooked(dt, time, trigger, tip);
        break;
    }
    if (this.line.visible) {
      const position = this.line.geometry.getAttribute('position');
      position.setXYZ(0, tip.x, tip.y, tip.z);
      position.setXYZ(1, this.float.position.x, this.float.position.y, this.float.position.z);
      position.needsUpdate = true;
    }
  }

  /** The stages with a fish: it comes, it bites, it is reeled. */
  private hooked(dt: number, time: number, trigger: Trigger, tip: Vector3): void {
    const fish = this.fish;
    if (fish === null || fish.removed || fish.down) {
      this.retrieve();
      return;
    }
    const [fx, fy, fz] = this.props.placeOf(fish);
    if (this.stage === 'coming') {
      const dx = this.float.position.x - fx;
      const dz = this.float.position.z - fz;
      const far = Math.hypot(dx, dz);
      const go = Math.min(far, SWIM * dt);
      if (far > 0.25) {
        this.face(fish, fx + (dx / far) * go, fy, fz + (dz / far) * go, Math.atan2(dx, dz), time);
      } else {
        this.stage = 'biting';
        this.age = 0;
        this.sounds.play('bite');
        this.arms.banner(this.arms.play.kit.bite, BITE);
      }
      return;
    }
    if (this.stage === 'biting') {
      this.float.position.y = -0.05 + Math.sin(time * 26) * 0.09;
      if (trigger.pressed) {
        this.screen.gauge('', 'cast', this.arms.play.kit.reel, new Meter({ kind: 'tug', zone: [0.35, 0.8], speed: 0.9, seconds: 2.5 }));
        this.arms.banner('', 0);
        this.from.copy(this.float.position);
        this.stage = 'reeling';
      } else if (this.age > BITE) {
        this.arms.banner(this.arms.play.kit.gotAway, 1.5);
        this.home(fish);
        this.retrieve();
      }
      return;
    }
    const meter = this.screen.meterOf('cast');
    if (meter === null) {
      this.retrieve();
      return;
    }
    const result = meter.step(dt, trigger.held, trigger.pressed);
    this.float.position.lerpVectors(this.from, tip, meter.progress * 0.7);
    this.float.position.y = 0.1 + Math.sin(time * 18) * 0.06;
    this.face(fish, this.float.position.x, fy, this.float.position.z, Math.atan2(this.float.position.x - tip.x, this.float.position.z - tip.z), time);
    if (Math.random() < dt * 8) {
      this.effects.burst([this.float.position.x, 0.15, this.float.position.z], { color: this.arms.play.blood, count: 4, speed: 1.6, size: 0.06 });
    }
    if (result === null) {
      return;
    }
    if (result.good) {
      this.arms.landed(fish);
      this.effects.burst([this.float.position.x, 0.6, this.float.position.z], { color: '#ffd35a', count: 30, speed: 3.5, size: 0.08 });
      this.homes.delete(fish);
      this.props.hide(fish, true);
    } else {
      this.arms.banner(this.arms.play.kit.snapped, 1.5);
      this.home(fish);
    }
    this.retrieve();
  }

  /** Puts a thing at a place, turned to a heading. */
  private face(fish: Entry, x: number, y: number, z: number, yaw: number, time: number): void {
    this.props.move(fish, x, y, z, time);
    fish.root.rotation.y = yaw;
  }

  /** Puts a fish back where it lives. */
  private home(fish: Entry): void {
    const home = this.homes.get(fish);
    if (home !== undefined) {
      this.props.move(fish, home.x, home.y, home.z, 0);
    }
  }

  /** Swims the free fish that live in water round their places. */
  private swim(time: number): void {
    for (const entry of this.arms.targets()) {
      if (entry === this.fish || entry.down || entry.hidden) {
        continue;
      }
      let home = this.homes.get(entry);
      if (home === undefined) {
        const [x, y, z] = this.props.placeOf(entry);
        if (this.water(x, z) === null) {
          continue;
        }
        home = { x, y, z, phase: this.homes.size * 2.1 };
        this.homes.set(entry, home);
      }
      const at = time * 0.8 + home.phase;
      this.face(entry, home.x + Math.sin(at) * 1.3, home.y, home.z + Math.cos(at) * 1.3, at + Math.PI / 2, time);
    }
  }
}
