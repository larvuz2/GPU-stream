/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The player's action (`world.play`): aiming, shooting, throwing, and photographing, with what is
 * held, what flies, what it does to what it meets, and what the screen shows for it.
 *
 * The aim is the camera's middle, so what the crosshair covers is what is hit. A shot with no
 * speed meets things at once (`aim.ts`); a flying one is stepped each frame and falls by the
 * play's `drop`. A creature is met by its box, scenery by the same columns that stop the player,
 * and anything else by its box, so aiming costs a few comparisons a thing and no mesh is searched.
 * A hit on something with health bursts in the play's `blood` color, stains the ground, pushes,
 * and takes health; any other hit leaves dust and a mark. The camera action harms nothing: it
 * takes a picture, and a creature in it counts as photographed.
 *
 * With `goal` `clear`, the player wins once every creature (or, where there is none, every thing
 * with health) is down or photographed, and the next press starts a new round.
 * @module
 */
import { BoxGeometry, Group, Mesh, MeshBasicMaterial, MeshLambertMaterial, Vector3, type BufferGeometry, type PerspectiveCamera, type Scene } from 'three';
import game from '../../../../game.json' with { type: 'json' };
import { rayBox, type Meeting, type Vector } from './aim';
import { blob, limb, merged, slab, spike, type Point } from './art';
import type { Effects } from './effects';
import type { Life } from './life';
import type { Entry, Props } from './props';
import type { Sounds } from './sounds';
import { topBar } from './ui';
import { columnsOf, LIMITS, nameOf, type Play, readPlay } from './things';
import { supportHeight, type World } from './world';

/** What a shot met. */
export interface Impact {
  /** The thing, or `null` for the ground. */
  entry: Entry | null;
  at: Vector;
  distance: number;
  normal: Vector;
}

/** What the loop hands the action each frame. */
export interface Trigger {
  /** Whether the fire button went down since the last frame. */
  pressed: boolean;
  /** Whether it is held. */
  held: boolean;
  /** Whether reload was asked. */
  reload: boolean;
}

/** What the action tells the rest of the game. */
export interface ActionEvents {
  fired(): void;
  hit(entry: Entry, at: Vector, distance: number, damage: number): void;
  down(entry: Entry): void;
  /** A press after the goal was reached asks for a new round. */
  again(): void;
}

/** A shot in flight. */
interface Flying {
  mesh: Mesh<BufferGeometry, MeshBasicMaterial>;
  at: Vector3;
  way: Vector3;
  left: number;
  trail: number;
}

/** What each amount of blood throws and leaves (`world.gore`). */
const GORE = game.world.gore;
/** Degrees within which a touch player's shot is pulled onto a creature. */
const TOUCH_ASSIST = 3.5;
/** How opaque a thing must be for a tap to meet it; less is glass, water, or a glow, which the tap passes. */
const SEE_THROUGH = 0.5;
/** Seconds after winning before a press starts again, so the last shot's press does not. */
const AGAIN_AFTER = 1.6;

/**
 * Builds what is held for an action, in meters, pointing along +z, its grip at the origin.
 *
 * @param action The action.
 * @returns Its parts.
 */
function held(action: Play['action']): BufferGeometry[] {
  const wood = '#6b4226';
  const steel = '#2e3238';
  switch (action) {
    case 'rifle':
      return [
        slab([0, -0.035, -0.22], [0.06, 0.11, 0.26], wood),
        slab([0, 0, 0.06], [0.055, 0.075, 0.34], steel),
        slab([0, -0.025, 0.28], [0.05, 0.05, 0.26], wood),
        limb([0, 0.012, 0.2], [0, 0.012, 0.74], 0.016, 0.014, steel, 8),
        limb([0, 0.085, -0.03], [0, 0.085, 0.22], 0.027, 0.027, '#15171a', 8),
        slab([0, 0.052, 0.09], [0.015, 0.04, 0.05], steel),
        slab([0, -0.085, 0.07], [0.035, 0.09, 0.07], '#15171a'),
      ];
    case 'shotgun':
      return [
        slab([0, -0.04, -0.22], [0.065, 0.11, 0.26], wood),
        slab([0, 0, 0.06], [0.065, 0.085, 0.3], steel),
        limb([-0.018, 0.015, 0.2], [-0.018, 0.015, 0.66], 0.02, 0.02, steel, 8),
        limb([0.018, 0.015, 0.2], [0.018, 0.015, 0.66], 0.02, 0.02, steel, 8),
        slab([0, -0.035, 0.34], [0.075, 0.055, 0.18], wood),
      ];
    case 'pistol':
      return [slab([0, 0.02, 0.1], [0.045, 0.065, 0.24], steel), slab([0, -0.06, 0.01], [0.042, 0.12, 0.065], '#15171a', 0.2)];
    case 'bow':
      return [
        limb([0, 0, 0.1], [0, 0.36, 0.01], 0.022, 0.014, wood, 6),
        limb([0, 0.36, 0.01], [0, 0.52, -0.09], 0.014, 0.006, wood, 6),
        limb([0, 0, 0.1], [0, -0.36, 0.01], 0.022, 0.014, wood, 6),
        limb([0, -0.36, 0.01], [0, -0.52, -0.09], 0.014, 0.006, wood, 6),
        limb([0, 0.52, -0.09], [0, -0.52, -0.09], 0.003, 0.003, '#eee8da', 4),
        limb([0.02, 0.01, -0.09], [0.02, 0.01, 0.42], 0.007, 0.007, '#c9a46a', 5),
        spike([0.02, 0.01, 0.42], [0.02, 0.01, 0.5], 0.022, '#9aa0a6', 4),
      ];
    case 'blaster':
      return [
        slab([0, 0, 0.1], [0.09, 0.12, 0.34], '#e8ecef'),
        slab([0, 0.02, 0.32], [0.06, 0.06, 0.16], steel),
        limb([0, 0.02, 0.4], [0, 0.02, 0.5], 0.04, 0.025, '#4dfcff', 8),
        slab([0, -0.1, 0.01], [0.05, 0.13, 0.07], steel, 0.2),
      ];
    case 'cast':
      return [
        limb([0, -0.05, -0.2], [0, -0.03, 0.12], 0.022, 0.02, '#3a2415', 8),
        limb([0, -0.03, 0.12], [0, 0.45, 1.15], 0.014, 0.004, '#c9a46a', 6),
        limb([0.03, -0.06, 0.05], [0.09, -0.06, 0.05], 0.045, 0.045, '#9aa0a6', 10),
      ];
    case 'water':
      return [
        slab([0, 0, 0.12], [0.085, 0.11, 0.34], '#ff8c1a'),
        blob([0, 0.11, 0.04], [0.07, 0.07, 0.11], '#4fd2ff'),
        limb([0, 0.01, 0.28], [0, 0.01, 0.46], 0.025, 0.018, '#2ecc71', 8),
        slab([0, -0.1, 0.01], [0.05, 0.13, 0.07], '#2ecc71', 0.2),
      ];
    case 'wand':
      return [limb([0, -0.04, -0.06], [0, 0.07, 0.42], 0.022, 0.01, wood, 6), blob([0, 0.085, 0.47], [0.045, 0.06, 0.045], '#c77dff', 0)];
    case 'camera':
      return [
        slab([0, 0, 0.04], [0.24, 0.15, 0.1], '#22252a'),
        limb([0, 0, 0.09], [0, 0, 0.18], 0.058, 0.052, '#101215', 14),
        limb([0, 0, 0.18], [0, 0, 0.185], 0.04, 0.04, '#5aa0d8', 14),
        slab([-0.07, 0.09, 0.04], [0.05, 0.03, 0.05], '#c43c3c'),
      ];
    case 'ball':
      return [blob([0, 0, 0.08], [0.09, 0.09, 0.09], '#ff7a3d')];
    case 'none':
      return [];
  }
}

/**
 * A shot's own shape in flight.
 *
 * @param play The play settings.
 * @returns A mesh pointing along +z.
 */
function projectile(play: Play): Mesh<BufferGeometry, MeshBasicMaterial> {
  const size = play.action === 'ball' ? 0.14 : play.action === 'wand' ? 0.12 : 0.06;
  const geometry =
    play.action === 'bow'
      ? merged([limb([0, 0, -0.55], [0, 0, 0.1], 0.012, 0.012, '#c9a46a', 5), spike([0, 0, 0.1], [0, 0, 0.22], 0.035, '#8b9096', 4)])
      : play.action === 'blaster'
        ? new BoxGeometry(0.06, 0.06, 0.7)
        : blob([0, 0, 0], [size, size, size], '#ffffff', 0);
  const material = new MeshBasicMaterial(play.action === 'bow' ? { vertexColors: true } : { color: play.color });
  return new Mesh(geometry, material);
}

/** Where each hand holds what an action uses, in the held model's coordinates: the right hand, then the left. */
const GRIPS: Readonly<Record<Play['action'], readonly [Point | null, Point | null]>> = {
  none: [null, null],
  rifle: [[0, -0.06, -0.06], [0, -0.06, 0.3]],
  shotgun: [[0, -0.06, -0.06], [0, -0.07, 0.34]],
  pistol: [[0, -0.06, 0.0], [0.03, -0.08, 0.01]],
  bow: [[0.02, 0.0, -0.09], [0, 0, 0.1]],
  blaster: [[0, -0.1, 0], [0, -0.07, 0.22]],
  water: [[0, -0.1, 0], [0, -0.06, 0.24]],
  wand: [[0, -0.02, -0.02], null],
  camera: [[-0.11, -0.03, 0.02], [0.11, -0.03, 0.02]],
  ball: [[0, -0.05, 0.05], null],
  cast: [[0, -0.05, -0.1], [0, -0.04, 0.08]],
};

/** Where on the character what an action uses is held, in a frame one unit tall. */
const CARRIED: Readonly<Partial<Record<Play['action'], Point>>> = {
  pistol: [-0.06, 0.72, 0.27],
  bow: [-0.05, 0.73, 0.24],
  wand: [-0.18, 0.66, 0.2],
  camera: [0, 0.84, 0.17],
  ball: [-0.2, 0.62, 0.14],
};
const CARRIED_LONG: Point = [-0.14, 0.72, 0.18];
const AT_SIDE: Point = [-0.27, 0.52, 0.2];

/** The player's action and everything about it. */
export class Arms {
  play: Play = readPlay({});
  /** Shots left before a reload. */
  ammo = 0;
  /** Times the action was used, and uses that reached something with health, and things brought down, this round. */
  shots = 0;
  hits = 0;
  fallen = 0;
  /** Whether the goal was reached. */
  won = false;
  /** How far the view is zoomed in now, eased toward what is asked. */
  zoomed = 1;
  private handGeometry: BufferGeometry | null = null;
  private readonly handMaterial = new MeshLambertMaterial({ vertexColors: true, flatShading: true });
  private cooldown = 0;
  private reloading = 0;
  private recoil = 0;
  private flashLeft = 0;
  private roundSeconds = 0;
  private wonFor = 0;
  private bannerLeft = 0;
  private vignette = 0;
  private hitMark = 0;
  private readonly flying: Flying[] = [];
  /** What is held: in the camera's frame in first person, else on the player's body. */
  readonly model = new Group();
  private readonly muzzle: Mesh<BufferGeometry, MeshBasicMaterial>;
  private readonly crosshair: HTMLElement;
  private readonly counter: HTMLElement;
  private readonly score: HTMLElement;
  private readonly bannerLine: HTMLElement;
  private readonly veil: HTMLElement;

  private readonly props: Props;
  private readonly effects: Effects;
  private readonly sounds: Sounds;
  private readonly life: Life;
  private readonly events: ActionEvents;
  private readonly scene: Scene;

  /**
   * The line shots take where the camera is no aim of the player's (a flat view): from the player
   * toward the pointer or the way they face. `null` aims through the camera.
   */
  line: { from: Vector; along: Vector } | null = null;

  /**
   * @param scene Where shots fly.
   * @param props The things.
   * @param effects The bursts, marks, and streaks.
   * @param sounds The sounds.
   * @param life What hurting does.
   * @param events What the rest of the game is told.
   */
  constructor(scene: Scene, props: Props, effects: Effects, sounds: Sounds, life: Life, events: ActionEvents) {
    this.scene = scene;
    this.props = props;
    this.effects = effects;
    this.sounds = sounds;
    this.life = life;
    this.events = events;
    const element = (className: string): HTMLElement => {
      const made = document.createElement('div');
      made.className = className;
      (className === 'score' ? topBar() : document.body).append(made);
      return made;
    };
    this.veil = element('veil');
    this.crosshair = element('crosshair');
    this.counter = element('ammo');
    this.score = element('score');
    this.bannerLine = element('banner');
    this.muzzle = new Mesh(new BoxGeometry(0.09, 0.09, 0.09), new MeshBasicMaterial({ color: '#ffd35a', transparent: true, opacity: 0.95 }));
    this.muzzle.rotation.set(0.6, 0.6, 0.6);
  }

  /** Whether the game gives the player an action. */
  get armed(): boolean {
    return this.play.action !== 'none';
  }

  /**
   * Takes a game's play settings; a changed action starts a new round.
   *
   * @param play The settings.
   */
  setPlay(play: Play): void {
    const changed = play.action !== this.play.action;
    this.play = play;
    this.sounds.setAmbience(play.ambience);
    if (changed) {
      this.model.clear();
      this.handGeometry?.dispose();
      this.handGeometry = null;
      const parts = held(play.action);
      if (parts.length > 0) {
        this.handGeometry = merged(parts);
        this.model.add(new Mesh(this.handGeometry, this.handMaterial));
      }
      this.muzzle.position.set(0, 0.012, play.action === 'rifle' ? 0.8 : play.action === 'shotgun' ? 0.72 : 0.52);
      this.muzzle.visible = false;
      this.model.add(this.muzzle);
      this.reset();
    }
    this.ammo = Math.min(this.ammo, play.ammo);
    const flat = play.view === 'top' || play.view === 'side' || play.view === 'fixed';
    this.crosshair.classList.toggle('on', this.armed && !flat && play.action !== 'cast');
    this.crosshair.classList.toggle('frame', play.action === 'camera');
  }

  /** Starts a new round. */
  reset(): void {
    this.ammo = this.play.ammo;
    this.shots = 0;
    this.hits = 0;
    this.fallen = 0;
    this.won = false;
    this.wonFor = 0;
    this.cooldown = 0;
    this.reloading = 0;
    this.roundSeconds = 0;
    this.bannerLeft = 0;
    this.vignette = 0;
    for (const shot of this.flying.splice(0)) {
      this.drop(shot);
    }
  }

  /**
   * Counts a thing as taken by means other than a shot: a fish landed.
   *
   * @param entry The thing.
   */
  landed(entry: Entry): void {
    entry.down = true;
    this.shots += 1;
    this.hits += 1;
    this.fallen += 1;
    this.sounds.play('down');
    this.banner(this.named(this.play.words.downText, entry), 2.5);
    this.events.down(entry);
  }

  /**
   * The things the goal is about.
   *
   * @returns Creatures where there are any, else everything with health.
   */
  targets(): Entry[] {
    const living = [...this.props.entries.values()].filter((entry) => entry.thing.health > 0);
    const creatures = living.filter((entry) => entry.thing.shape === 'animal');
    return creatures.length > 0 ? creatures : living;
  }

  /** How many targets still stand. */
  left(): number {
    return this.targets().filter((entry) => !(this.play.action === 'camera' ? entry.seen : entry.down)).length;
  }

  /** Shows a line in the middle of the screen. */
  banner(text: string, seconds = 3): void {
    this.bannerLine.textContent = text;
    this.bannerLeft = text === '' ? 0 : seconds;
    this.bannerLine.classList.toggle('on', text !== '');
  }

  /** The banner's line while it shows, else the empty string. */
  get bannerText(): string {
    return this.bannerLeft > 0 ? this.bannerLine.textContent : '';
  }

  /** Flashes the screen red, as a bite does. */
  bitten(): void {
    this.vignette = 0.8;
    this.sounds.play('bite');
  }

  /** Starts a reload where one is wanted. */
  reload(): void {
    if (this.play.ammo > 0 && this.ammo < this.play.ammo && this.reloading <= 0 && !this.won) {
      this.reloading = this.play.reload;
      this.sounds.play('reload');
    }
  }

  /**
   * What the middle of a view meets.
   *
   * @param camera The view.
   * @param world The world.
   * @param skip How far in front of the camera the aim starts, past the player's own body.
   * @returns The meeting, or `null` for the open sky.
   */
  aimed(camera: PerspectiveCamera, world: World, skip: number): Impact | null {
    if (this.line !== null) {
      return this.cast(this.line.from, this.line.along, this.play.range, world);
    }
    const along = new Vector3();
    camera.getWorldDirection(along);
    const from = camera.position.clone().addScaledVector(along, skip);
    return this.cast([from.x, from.y, from.z], [along.x, along.y, along.z], this.play.range, world);
  }

  /**
   * What a ray meets first: a thing, or the ground.
   *
   * @param from Its start.
   * @param along Its direction, a unit vector.
   * @param reach How far it goes.
   * @param world The world, whose floor it meets.
   * @param past A thing the ray goes through.
   * @param soft Whether what is walked through (a coin, a crop) is met too, and what is see-through
   *   (less than {@link SEE_THROUGH} opaque) is passed, as a tap does.
   * @returns The meeting, or `null`.
   */
  cast(from: Vector, along: Vector, reach: number, world: World, past: Entry | null = null, soft = false): Impact | null {
    let best: (Meeting & { entry: Entry | null }) | null = null;
    const offer = (entry: Entry | null, met: Meeting | null): void => {
      if (met !== null && (best === null || met.distance < best.distance)) {
        best = { ...met, entry };
      }
    };
    for (const entry of this.props.entries.values()) {
      const { thing } = entry;
      if (entry === past || entry.hidden || thing.shape === 'light' || thing.shape === 'path' || thing.opacity < (soft ? SEE_THROUGH : 0.05)) {
        continue;
      }
      const place = this.props.placeOf(entry);
      const columns = thing.shape === 'scenery' ? columnsOf(thing, place, world.spawn) : [];
      if (thing.shape === 'scenery' && (columns.length > 0 || !(soft || thing.health > 0))) {
        for (const column of columns) {
          offer(
            entry,
            rayBox(from, along, [(column.x0 + column.x1) / 2, column.bottom, (column.z0 + column.z1) / 2], [column.x1 - column.x0, column.top - column.bottom, column.z1 - column.z0], 0, reach),
          );
        }
        continue;
      }
      const [width, height, depth] = thing.size;
      // A fallen creature lies low; a standing one is given a little room around it.
      const size: Vector =
        thing.shape === 'animal' ? (entry.down ? [height, width, depth] : [width * 1.15, height * 1.05, depth * 1.05]) : [width, height, depth];
      offer(entry, rayBox(from, along, place, size, entry.root.rotation.y, reach));
    }
    const floor = world.floor;
    if (floor !== null && along[1] < -1e-6) {
      const distance = (world.floorTop - from[1]) / along[1];
      const x = from[0] + along[0] * distance;
      const z = from[2] + along[2] * distance;
      if (distance > 0 && distance <= reach && x >= floor.x0 && x <= floor.x1 && z >= floor.z0 && z <= floor.z1) {
        offer(null, { distance, normal: [0, 1, 0] });
      }
    }
    // Read through a widening, since the assignments happen in a closure the flow analysis does not follow.
    const found = best as (Meeting & { entry: Entry | null }) | null;
    if (found === null) {
      return null;
    }
    const { distance, normal, entry } = found;
    return { entry, distance, normal, at: [from[0] + along[0] * distance, from[1] + along[1] * distance, from[2] + along[2] * distance] };
  }

  /**
   * Fires once: the sound, the kick, the flash, and the shots.
   *
   * @param camera The view aimed with.
   * @param world The world.
   * @param skip How far the aim starts in front of the camera.
   * @param assist Whether to pull a near miss onto a creature, for a touch screen.
   */
  private fire(camera: PerspectiveCamera, world: World, skip: number, assist: boolean): void {
    const { play } = this;
    this.shots += 1;
    this.cooldown = play.cooldown;
    this.recoil = 1;
    this.flashLeft = this.line === null && (play.action === 'rifle' || play.action === 'shotgun' || play.action === 'pistol' || play.action === 'blaster') ? 0.05 : 0;
    this.sounds.play(play.action === 'none' ? 'rifle' : play.action);
    const forward = new Vector3();
    camera.getWorldDirection(forward);
    const eye = camera.position.clone().addScaledVector(forward, skip);
    if (this.line !== null) {
      forward.set(...this.line.along);
      eye.set(...this.line.from);
    }
    if (assist) {
      this.assisted(eye, forward);
    }
    if (play.ammo > 0) {
      this.ammo -= 1;
    }
    const tip = new Vector3();
    this.muzzle.getWorldPosition(tip);
    if (this.line !== null) {
      tip.copy(eye).addScaledVector(forward, 0.7);
    }
    this.events.fired();
    if (play.action !== 'camera' && play.action !== 'water' && play.action !== 'ball') {
      this.life.alarm([eye.x, eye.y, eye.z]);
    }
    const right = new Vector3().crossVectors(forward, camera.up).normalize();
    const up = new Vector3().crossVectors(right, forward);
    for (let i = 0; i < play.pellets; i += 1) {
      const stray = Math.tan((play.spread * Math.PI) / 180) * Math.sqrt(Math.random());
      const around = Math.random() * Math.PI * 2;
      const way = forward
        .clone()
        .addScaledVector(right, Math.cos(around) * stray)
        .addScaledVector(up, Math.sin(around) * stray)
        .normalize();
      const impact = this.cast([eye.x, eye.y, eye.z], [way.x, way.y, way.z], play.range, world);
      if (play.action === 'camera') {
        this.photograph(impact);
      } else if (play.speed === 0) {
        const end = impact === null ? eye.clone().addScaledVector(way, play.range) : new Vector3(...impact.at);
        this.effects.streak(tip, end, play.color, 0.015);
        if (impact !== null) {
          this.land(impact, [way.x, way.y, way.z], world);
        }
      } else if (this.flying.length < LIMITS.shots) {
        // Flies from the muzzle to what the crosshair covers.
        const toward = impact === null ? eye.clone().addScaledVector(way, Math.min(60, play.range)) : new Vector3(...impact.at);
        const flight = toward.sub(tip).normalize();
        if (play.drop > 0 && impact !== null) {
          // Lifted to meet the aim despite the fall.
          const seconds = impact.distance / play.speed;
          flight.multiplyScalar(play.speed);
          flight.y += 0.5 * play.drop * seconds;
        } else {
          flight.multiplyScalar(play.speed);
        }
        const mesh = projectile(play);
        mesh.position.copy(tip);
        this.scene.add(mesh);
        this.flying.push({ mesh, at: tip.clone(), way: flight, left: play.range / play.speed + 0.5, trail: 0 });
      }
    }
    if (play.ammo > 0 && this.ammo <= 0) {
      this.reload();
    }
  }

  /** Turns an aim a few degrees onto the creature nearest its line. */
  private assisted(eye: Vector3, forward: Vector3): void {
    let best = Math.cos((TOUCH_ASSIST * Math.PI) / 180);
    const found = new Vector3();
    for (const entry of this.props.entries.values()) {
      if (entry.down || entry.hidden || entry.thing.health <= 0) {
        continue;
      }
      const [x, y, z] = this.props.placeOf(entry);
      const to = new Vector3(x, y + entry.thing.size[1] * 0.6, z).sub(eye).normalize();
      if (to.dot(forward) > best) {
        best = to.dot(forward);
        found.copy(to);
      }
    }
    if (found.lengthSq() > 0) {
      forward.copy(found);
    }
  }

  /** Takes a picture: the screen blinks, and a creature in the middle of it is photographed. */
  private photograph(impact: Impact | null): void {
    this.veil.classList.remove('shot');
    // Measuring the veil makes the page forget the last blink, so this one plays from its start.
    this.veil.getBoundingClientRect();
    this.veil.classList.add('shot');
    const entry = impact?.entry;
    if (entry !== undefined && entry !== null && entry.thing.health > 0 && !entry.down && impact !== null) {
      this.hits += 1;
      this.hitMark = 0.25;
      if (!entry.seen) {
        entry.seen = true;
        this.fallen += 1;
        this.banner(this.named(this.play.words.downText, entry), 1.6);
        this.events.hit(entry, impact.at, impact.distance, 0);
      }
    }
  }

  /**
   * What a shot does where it ends.
   *
   * @param impact What it met.
   * @param along Which way it was going.
   */
  private land(impact: Impact, along: Vector, world: World): void {
    const { play } = this;
    const { entry, at, normal, distance } = impact;
    const wet = play.action === 'water' || play.action === 'ball';
    if (entry !== null && entry.thing.health > 0 && !entry.down) {
      this.hits += 1;
      this.hitMark = 0.18;
      this.sounds.play('hit');
      const push = play.knockback / Math.max(1, entry.thing.size[2]);
      const flat = Math.hypot(along[0], along[2]) || 1;
      const felled = this.life.hurt(entry, play.damage, [(along[0] / flat) * push, (along[2] / flat) * push]);
      const living = entry.thing.shape === 'animal';
      const color = living ? play.blood : entry.thing.color;
      const gore = living ? GORE[play.gore] : GORE.moderate;
      const spray = felled ? gore.drops * 2 : gore.drops;
      this.effects.burst(at, { color, count: spray, speed: gore.speed, size: gore.size, along: [along[0], 0.45, along[2]], stains: living });
      if (living) {
        if (gore.puff > 0) {
          this.effects.puff(at, color, gore.puff * (felled ? 1.4 : 1));
        }
        if (gore.stain > 0) {
          this.stain(entry, color, gore.stain);
        }
        this.splash(at, along, color, gore.splashes, entry, world);
      }
      this.events.hit(entry, at, distance, play.damage);
      if (felled) {
        this.fallen += 1;
        this.sounds.play('down');
        if (living) {
          if (gore.pool > 0) {
            const [x, y, z] = this.props.placeOf(entry);
            this.effects.pool([x, y, z], gore.pool * Math.max(0.7, entry.thing.size[2]), color, gore.spreading);
          }
          this.banner(this.named(play.words.downText, entry), 1.6);
        } else {
          this.effects.burst(at, { color, count: 50, speed: 5, size: 0.14 });
        }
        this.events.down(entry);
      }
      return;
    }
    const ground = entry === null;
    const color = wet ? play.color : ground ? '#b59a72' : entry.thing.color;
    this.effects.burst(at, { color, count: wet ? 8 : 7, speed: 2.2, size: 0.04, along: normal });
    if (entry === null || entry.thing.shape === 'box' || entry.thing.shape === 'ramp' || entry.thing.shape === 'cylinder') {
      this.effects.mark(at, normal, wet ? 0.5 : 0.11, wet ? play.color : '#26211c');
    }
  }

  /** A line with `{name}` filled in by what a thing is called. */
  private named(line: string, entry: Entry): string {
    return line.replace('{name}', nameOf(entry.thing, this.play.kit.names));
  }

  /** Stains the ground under a creature. */
  private stain(entry: Entry, color: string, size: number): void {
    const [x, y, z] = this.props.placeOf(entry);
    const spread = entry.thing.size[2] * 0.35;
    this.effects.mark([x + (Math.random() - 0.5) * spread, y, z + (Math.random() - 0.5) * spread], [0, 1, 0], size, color);
  }

  /**
   * Throws splashes past what was hit, onto the ground and whatever stands near.
   *
   * @param at Where it was hit.
   * @param along Which way the shot was going.
   * @param color The splashes' color.
   * @param count How many.
   * @param from What was hit, which takes none.
   * @param world The world.
   */
  private splash(at: Vector, along: Vector, color: string, count: number, from: Entry, world: World): void {
    for (let i = 0; i < count; i += 1) {
      const way = new Vector3(
        along[0] + (Math.random() - 0.5) * 1.6,
        -Math.random() * 0.9,
        along[2] + (Math.random() - 0.5) * 1.6,
      ).normalize();
      const impact = this.cast(at, [way.x, way.y, way.z], 6, world, from);
      if (impact !== null) {
        this.effects.mark(impact.at, impact.normal, 0.25 + Math.random() * 0.55, color);
      }
    }
  }

  /** Takes a shot out of the air. */
  private drop(shot: Flying): void {
    shot.mesh.removeFromParent();
    shot.mesh.geometry.dispose();
    shot.mesh.material.dispose();
  }

  /**
   * One frame of the action.
   *
   * @param dt Seconds since the last frame.
   * @param trigger The buttons.
   * @param camera The view.
   * @param world The world.
   * @param skip How far the aim starts in front of the camera, past the player.
   * @param zoom Whether zoom is held.
   * @param touch Whether the screen is a touch screen.
   */
  update(dt: number, trigger: Trigger, camera: PerspectiveCamera, world: World, skip: number, zoom: boolean, touch: boolean): void {
    const { play } = this;
    this.zoomed += ((zoom && this.armed ? play.zoom : 1) - this.zoomed) * Math.min(1, dt * 12);
    this.cooldown = Math.max(0, this.cooldown - dt);
    if (this.reloading > 0) {
      this.reloading -= dt;
      if (this.reloading <= 0) {
        this.ammo = play.ammo;
      }
    }
    if (this.won) {
      this.wonFor += dt;
      if (trigger.pressed && this.wonFor > AGAIN_AFTER) {
        this.events.again();
        return;
      }
    } else {
      this.roundSeconds += dt;
    }
    // A rod is cast and reeled by `angler.ts`, which lands its fish through `Arms.landed`.
    if (this.armed && play.action !== 'cast') {
      if (trigger.reload) {
        this.reload();
      }
      const wants = trigger.pressed || (trigger.held && play.auto);
      if (wants && this.cooldown <= 0 && this.reloading <= 0 && !this.won) {
        if (play.ammo > 0 && this.ammo <= 0) {
          this.sounds.play('empty');
          this.reload();
        } else {
          this.fire(camera, world, skip, touch);
        }
      }
    }
    this.fly(dt, world);
    this.recoil = Math.max(0, this.recoil - dt * 6);
    this.flashLeft -= dt;
    this.muzzle.visible = this.flashLeft > 0;
    if (play.goal === 'clear' && !this.won && this.shots > 0 && this.targets().length > 0 && this.left() === 0) {
      this.won = true;
      this.sounds.play('win');
      const taken = Math.round(this.roundSeconds);
      const { words } = play;
      const line = words.winText.replace('{count}', String(this.targets().length)).replace('{time}', `${Math.floor(taken / 60)}:${String(taken % 60).padStart(2, '0')}`);
      const { kit } = play;
      const again = words.againText || (touch ? kit.tapAgain.replace('{fire}', words.fireText) : kit.clickAgain);
      this.banner(`${line}\n${again}`, 1e9);
    }
    this.show(dt, camera, world, skip);
  }

  /** Steps the shots in the air. */
  private fly(dt: number, world: World): void {
    for (let i = this.flying.length - 1; i >= 0; i -= 1) {
      const shot = this.flying[i];
      if (shot === undefined) {
        continue;
      }
      shot.way.y -= this.play.drop * dt;
      const step = shot.way.clone().multiplyScalar(dt);
      const length = step.length();
      const unit = step.clone().normalize();
      const impact = this.cast([shot.at.x, shot.at.y, shot.at.z], [unit.x, unit.y, unit.z], length, world);
      shot.at.add(step);
      shot.left -= dt;
      shot.mesh.position.copy(shot.at);
      shot.mesh.lookAt(shot.at.x + unit.x, shot.at.y + unit.y, shot.at.z + unit.z);
      shot.trail -= dt;
      if (shot.trail <= 0 && (this.play.action === 'wand' || this.play.action === 'water')) {
        shot.trail = 0.03;
        this.effects.burst([shot.at.x, shot.at.y, shot.at.z], { color: this.play.color, count: 1, speed: 0.6, size: 0.045 });
      }
      const sunk = shot.at.y < supportHeight(world, shot.at.x, shot.at.z, 0, shot.at.y) - 0.5;
      if (impact !== null) {
        this.land(impact, [unit.x, unit.y, unit.z], world);
      }
      if (impact !== null || shot.left <= 0 || sunk) {
        this.drop(shot);
        this.flying.splice(i, 1);
      }
    }
  }

  /** Brings the screen's own marks up to date. */
  private show(dt: number, camera: PerspectiveCamera, world: World, skip: number): void {
    const { play } = this;
    this.bannerLeft = Math.max(0, this.bannerLeft - dt);
    this.bannerLine.classList.toggle('on', this.bannerLeft > 0);
    this.vignette = Math.max(0, this.vignette - dt);
    this.veil.style.boxShadow = this.vignette > 0 ? `inset 0 0 ${Math.round(160 * this.vignette)}px ${Math.round(50 * this.vignette)}px rgba(190, 0, 0, 0.8)` : '';
    this.hitMark = Math.max(0, this.hitMark - dt);
    if (this.armed) {
      this.crosshair.classList.toggle('hit', this.hitMark > 0);
      const over = this.aimed(camera, world, skip)?.entry;
      this.crosshair.classList.toggle('over', over !== undefined && over !== null && over.thing.health > 0 && !over.down);
    }
    const ammo = !this.armed || play.ammo === 0 ? '' : this.reloading > 0 ? play.words.reloadText : `${this.ammo} / ${play.ammo}`;
    if (this.counter.textContent !== ammo) {
      this.counter.textContent = ammo;
    }
    const targets = play.goal === 'clear' ? this.targets().length : 0;
    const score = targets === 0 ? '' : `${play.words.scoreText}: ${targets - this.left()} / ${targets}`;
    if (this.score.textContent !== score) {
      this.score.textContent = score;
    }
  }

  /**
   * Where the hands go on what is held, once {@link Arms.poseModel} has placed it on the character.
   *
   * @returns The right hand's point and the left's, in the character's frame, `null` for a free hand.
   */
  grips(): [Vector3 | null, Vector3 | null] {
    const at = (point: Point | null): Vector3 | null =>
      point === null ? null : new Vector3(...point).multiply(this.model.scale).applyQuaternion(this.model.quaternion).add(this.model.position);
    const [right, left] = GRIPS[this.play.action];
    return [at(right), at(left)];
  }

  /**
   * How what is held sits and kicks.
   *
   * @param camera The view, whose width places it from the eyes.
   * @param first Whether it is in the camera's frame.
   * @param time Seconds of game time, for its sway.
   * @param moving The player's speed.
   * @param hands Whether the character holds things in hands of its own; a model or a picture has it at its side.
   */
  poseModel(camera: PerspectiveCamera, first: boolean, time: number, moving: number, hands: boolean): void {
    const kick = this.recoil * this.recoil;
    if (first) {
      const sway = Math.sin(time * 8) * 0.006 * Math.min(1, moving / 3);
      const aiming = Math.min(1, Math.max(0, (this.zoomed - 1) / Math.max(0.01, this.play.zoom - 1)));
      // Toward the lower right of the view, however narrow the screen.
      const wide = Math.tan((camera.fov * Math.PI) / 360) * camera.aspect * 0.48;
      const x = (this.play.action === 'camera' ? 0 : Math.min(0.2, wide * 0.68)) * (1 - aiming);
      this.model.position.set(x + sway, -0.2 + aiming * 0.085 - Math.abs(sway) - (this.reloading > 0 ? 0.18 : 0), -0.48 + kick * 0.09);
      // Turned to point ahead: the camera looks along its own -z, the parts along +z.
      this.model.rotation.set(kick * 0.16 + (this.reloading > 0 ? -0.5 : 0), Math.PI + (this.play.action === 'bow' ? 0.15 : 0), this.play.action === 'bow' ? -0.25 : 0);
      this.model.scale.setScalar(this.play.action === 'camera' && aiming > 0.5 ? 0.001 : 0.85 * Math.min(1, 0.55 + camera.aspect * 0.4));
    } else {
      // In the character's frame, whose height is 1.
      const [x, y, z] = hands ? (CARRIED[this.play.action] ?? CARRIED_LONG) : AT_SIDE;
      this.model.position.set(x, y, z - kick * 0.03);
      this.model.rotation.set(-kick * 0.2, 0, 0);
      this.model.scale.setScalar(0.62);
    }
  }
}
