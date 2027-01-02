/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The creatures the game makes by code (`animal` things): a low-poly body per species, built from
 * joints that walk, run, flap, hop, and fall, so a world has living animals before any model is made.
 *
 * A {@link Creature} is built at its species' natural size (`world.natural.species`), standing on
 * y 0 and facing +z, and is scaled to the thing's size by whoever shows it. Its parts share one
 * material of its own, so a hit can flash it without touching any other. The gait is a function of
 * the ground speed: legs swing in diagonal pairs at a walk and in front and back pairs at a run,
 * the rabbit hops, the bird flaps, and the zombie shambles with its arms out. A `person` and a `zombie` are
 * {@link PersonRig} bodies in their outfit, which topple onto their backs. Either can hold a pose
 * ({@link Stance}) in place of its gait: sitting, lying, diving, or cheering.
 * @module
 */
import { Group, Mesh, MeshLambertMaterial, type BufferGeometry } from 'three';
import { blob, limb, merged, shade, slab, spike, type Point } from './art';
import { PersonRig, type Outfit } from './people';
import { outfitLook, type Species, type Stance } from './things';

/** What a joint does with the gait. */
type Role = 'leg' | 'knee' | 'arm' | 'wing' | 'head' | 'tail';

/** A joint that moves: what it is, where in the stride it is, and its group. */
interface Joint {
  role: Role;
  group: Group;
  /** Where in a stride it is, in turns, walking and running. */
  walk: number;
  run: number;
  /** An arm's resting angle forward and how far it swings, in radians. */
  base?: number;
  swing?: number;
}

/** How tall a person is built, in meters. */
const PERSON_HEIGHT = 1.75;

/** A four-legged body's measures, in meters. */
interface Frame {
  coat: string;
  belly: string;
  dark: string;
  /** The middle of the body and its half sizes. */
  bodyY: number;
  body: Point;
  /** How much bigger the shoulders are than the hips. */
  chest: number;
  /** Where the legs hang from: half the width between them, half the length, and the height. */
  hip: Point;
  legs: number;
  /** Where the neck ends, which the head sits on. */
  neck: Point;
  neckWidth: number;
  head: Point;
  muzzle: number;
  ears: number;
  tail: number;
  tailWidth: number;
}

const DEER: Frame = { coat: '#a9692f', belly: '#e6c9a0', dark: '#3d2a1c', bodyY: 1.0, body: [0.21, 0.25, 0.52], chest: 1.08, hip: [0.13, 0.37, 0.94], legs: 0.062, neck: [0, 1.45, 0.72], neckWidth: 0.1, head: [0.11, 0.12, 0.17], muzzle: 0.15, ears: 0.17, tail: 0.16, tailWidth: 0.06 };
const BOAR: Frame = { coat: '#4b3b31', belly: '#6b564a', dark: '#241b16', bodyY: 0.56, body: [0.29, 0.31, 0.56], chest: 1.18, hip: [0.18, 0.34, 0.42], legs: 0.085, neck: [0, 0.6, 0.6], neckWidth: 0.2, head: [0.19, 0.2, 0.24], muzzle: 0.2, ears: 0.13, tail: 0.2, tailWidth: 0.025 };
const WOLF: Frame = { coat: '#767c84', belly: '#c9ccd0', dark: '#33363c', bodyY: 0.64, body: [0.18, 0.21, 0.46], chest: 1.14, hip: [0.12, 0.33, 0.6], legs: 0.062, neck: [0, 0.86, 0.6], neckWidth: 0.12, head: [0.12, 0.12, 0.16], muzzle: 0.18, ears: 0.13, tail: 0.46, tailWidth: 0.085 };
const FOX: Frame = { coat: '#d1621d', belly: '#f4e7d6', dark: '#2b1a12', bodyY: 0.38, body: [0.12, 0.13, 0.31], chest: 1.08, hip: [0.08, 0.21, 0.34], legs: 0.04, neck: [0, 0.52, 0.4], neckWidth: 0.075, head: [0.095, 0.09, 0.11], muzzle: 0.13, ears: 0.11, tail: 0.46, tailWidth: 0.095 };
const BEAR: Frame = { coat: '#5a3b24', belly: '#6e4a2e', dark: '#241710', bodyY: 0.92, body: [0.45, 0.46, 0.72], chest: 1.14, hip: [0.3, 0.46, 0.68], legs: 0.17, neck: [0, 1.12, 0.92], neckWidth: 0.28, head: [0.27, 0.25, 0.27], muzzle: 0.18, ears: 0.11, tail: 0.08, tailWidth: 0.07 };
const RABBIT: Frame = { coat: '#a89484', belly: '#e9ded3', dark: '#4a3b31', bodyY: 0.2, body: [0.12, 0.13, 0.19], chest: 0.85, hip: [0.08, 0.1, 0.17], legs: 0.038, neck: [0, 0.31, 0.19], neckWidth: 0.08, head: [0.085, 0.085, 0.095], muzzle: 0.05, ears: 0.2, tail: 0.04, tailWidth: 0.055 };

const CAT: Frame = { coat: '#e08a3c', belly: '#f5e2c8', dark: '#4a2f1e', bodyY: 0.27, body: [0.1, 0.11, 0.24], chest: 1.0, hip: [0.065, 0.16, 0.25], legs: 0.036, neck: [0, 0.37, 0.28], neckWidth: 0.065, head: [0.12, 0.105, 0.105], muzzle: 0.035, ears: 0.1, tail: 0.36, tailWidth: 0.04 };
const DOG: Frame = { coat: '#b07a45', belly: '#ead7bb', dark: '#3a271a', bodyY: 0.46, body: [0.15, 0.17, 0.34], chest: 1.1, hip: [0.1, 0.25, 0.4], legs: 0.055, neck: [0, 0.68, 0.42], neckWidth: 0.1, head: [0.13, 0.125, 0.13], muzzle: 0.11, ears: 0.13, tail: 0.28, tailWidth: 0.038 };

/** A creature in the scene: its body, its joints, and how it moves. */
export class Creature {
  /** Placed and scaled by whoever shows it. */
  readonly object = new Group();
  /** Bobs, pitches, and falls over, inside {@link Creature.object}. */
  private readonly pose = new Group();
  private readonly joints: Joint[] = [];
  private readonly geometries: BufferGeometry[] = [];
  private readonly material = new MeshLambertMaterial({ vertexColors: true, flatShading: true });
  private readonly species: Species;
  /** A person's body, or `null` for an animal. */
  private rig: PersonRig | null = null;
  /** Where in its stride it is, in turns. */
  private stride = 0;
  /** Seconds left of the flash a hit gives. */
  private flash = 0;
  /** How far it has fallen, from 0 standing to 1 lying. */
  private fall = 0;
  /** The pose it holds. */
  stance: Stance = 'none';
  /** The pose its joints were last set to. */
  private shown: Stance = 'none';
  /** A person's arms' own tilt off the body, which a pose changes. */
  private readonly tucks = new Map<Group, number>();

  /**
   * Builds a species' body.
   *
   * @param species Which creature.
   * @param color What recolors its coat or jacket, or `null` for its own.
   * @param outfit What a person wears.
   */
  constructor(species: Species, color: string | null, outfit: Outfit = 'villager') {
    this.species = species;
    this.object.add(this.pose);
    switch (species) {
      case 'bird':
        this.bird(color ?? '#2f7d4f');
        break;
      case 'zombie':
        this.person('zombie', color);
        break;
      case 'person':
        this.person(outfit, color);
        break;
      default: {
        const frames: Record<Exclude<Species, 'bird' | 'zombie' | 'person'>, Frame> = {
          deer: DEER,
          boar: BOAR,
          wolf: WOLF,
          fox: FOX,
          bear: BEAR,
          rabbit: RABBIT,
          cat: CAT,
          dog: DOG,
        };
        const own = frames[species];
        this.quadruped(color === null ? own : { ...own, coat: color, belly: shade(color, 0.35) });
      }
    }
  }

  /**
   * Adds a mesh of merged parts to a group.
   *
   * @param group The group.
   * @param parts The parts.
   */
  private mesh(group: Group, parts: BufferGeometry[]): void {
    const geometry = merged(parts);
    this.geometries.push(geometry);
    const mesh = new Mesh(geometry, this.material);
    mesh.castShadow = true;
    group.add(mesh);
  }

  /**
   * Adds a joint: a group that turns about a point, holding parts given relative to it.
   *
   * @param parent The group it hangs from.
   * @param at Where it turns, in its parent.
   * @param role What it does.
   * @param walk Its place in a walking stride.
   * @param run Its place in a running stride.
   * @param parts Its parts.
   * @returns The joint's group.
   */
  private joint(parent: Group, at: Point, role: Role, walk: number, run: number, parts: BufferGeometry[]): Group {
    const group = new Group();
    group.position.set(at[0], at[1], at[2]);
    this.mesh(group, parts);
    parent.add(group);
    this.joints.push({ role, group, walk, run });
    return group;
  }

  /**
   * Builds a four-legged body.
   *
   * @param f Its measures.
   */
  private quadruped(f: Frame): void {
    const [rx, ry, rz] = f.body;
    const y = f.bodyY;
    const body = [
      blob([0, y, -rz * 0.38], [rx * 0.95, ry * 0.95, rz * 0.68], f.coat),
      blob([0, y + ry * 0.04, rz * 0.34], [rx * f.chest, ry * f.chest, rz * 0.68], f.coat),
      blob([0, y - ry * 0.36, 0.02], [rx * 0.82, ry * 0.68, rz * 0.82], f.belly),
      limb([0, y + ry * 0.2, rz * 0.6], f.neck, f.neckWidth * 1.5, f.neckWidth, f.coat, 7),
    ];
    if (this.species === 'deer') {
      body.push(blob([0, y + 0.02, -rz * 0.98], [rx * 0.6, ry * 0.62, 0.07], '#f2e8da'));
    }
    if (this.species === 'boar') {
      for (let i = 0; i < 7; i += 1) {
        const z = 0.34 - i * 0.12;
        body.push(spike([0, y + ry * 0.95, z], [0, y + ry * 0.95 + 0.14 - i * 0.012, z - 0.06], 0.035, f.dark, 4));
      }
    }
    this.mesh(this.pose, body);
    this.head(f);
    const [hx, hz, hy] = f.hip;
    const upper = hy * 0.52;
    const legs: readonly (readonly [number, number, number, number])[] = [
      // x side, z end, walking phase, running phase
      [-1, 1, 0, 0],
      [1, 1, 0.5, 0.06],
      [-1, -1, 0.5, 0.5],
      [1, -1, 0, 0.56],
    ];
    for (const [side, end, walk, run] of legs) {
      const thick = f.legs * (end < 0 ? 1.25 : 1);
      const hip = this.joint(this.pose, [side * hx, hy, end * hz], 'leg', walk, run, [
        blob([0, -upper * 0.12, 0], [thick * 1.25, upper * 0.42, thick * 1.6], f.coat),
        limb([0, 0, 0], [0, -upper, end < 0 ? -0.05 * hy : 0], thick, thick * 0.66, f.coat),
      ]);
      const lower = hy - upper;
      this.joint(hip, [0, -upper, end < 0 ? -0.05 * hy : 0], 'knee', walk, run, [
        limb([0, 0, 0], [0, -lower + 0.05, end < 0 ? 0.05 * hy : 0.01], thick * 0.62, thick * 0.45, this.species === 'fox' ? f.dark : f.coat),
        slab([0, -lower + 0.025, (end < 0 ? 0.05 * hy : 0.01) + thick * 0.25], [thick * 1.15, 0.05, thick * 1.7], f.dark),
      ]);
    }
    this.tail(f);
  }

  /**
   * Builds the head: skull, muzzle, nose, eyes, ears, and the species' own, on a joint that nods.
   *
   * @param f The body's measures.
   */
  private head(f: Frame): void {
    const [rx, ry, rz] = f.head;
    const parts = [
      blob([0, 0.03, 0.04], [rx, ry, rz], f.coat),
      limb([0, 0, rz * 0.6], [0, -ry * 0.28, rz * 0.6 + f.muzzle], ry * 0.66, ry * 0.36, this.species === 'fox' || this.species === 'wolf' ? f.belly : f.coat),
      blob([0, -ry * 0.24, rz * 0.62 + f.muzzle], [ry * 0.3, ry * 0.26, ry * 0.24], f.dark, 0),
    ];
    for (const side of [-1, 1]) {
      parts.push(blob([side * rx * 0.86, ry * 0.32, rz * 0.5], [0.022 + rx * 0.06, 0.022 + rx * 0.06, 0.022 + rx * 0.06], '#14100c', 0));
      const base: Point = [side * rx * 0.62, ry * 0.7, -rz * 0.15];
      if (this.species === 'bear') {
        parts.push(blob([base[0], base[1] + f.ears * 0.45, base[2]], [f.ears * 0.6, f.ears * 0.6, f.ears * 0.3], f.coat));
      } else if (this.species === 'dog') {
        // Hanging beside the head.
        parts.push(blob([side * rx * 1.02, ry * 0.05, -rz * 0.1], [f.ears * 0.28, f.ears * 0.8, f.ears * 0.5], f.dark));
      } else {
        const tip: Point = [base[0] + side * f.ears * (this.species === 'deer' ? 0.75 : 0.2), base[1] + f.ears, base[2] - f.ears * 0.2];
        parts.push(spike(base, tip, f.ears * 0.33, f.coat, 4));
      }
      if (this.species === 'boar') {
        parts.push(spike([side * ry * 0.5, -ry * 0.4, rz * 0.7 + f.muzzle * 0.55], [side * ry * 0.95, ry * 0.1, rz * 0.8 + f.muzzle * 0.7], 0.028, '#f1ead8', 5));
      }
      if (this.species === 'deer') {
        const root: Point = [side * 0.055, 0.11, -0.02];
        const mid: Point = [side * 0.17, 0.3, -0.07];
        const top: Point = [side * 0.21, 0.47, 0.02];
        const bone = '#d9c29a';
        parts.push(
          limb(root, mid, 0.022, 0.017, bone, 5),
          limb(mid, top, 0.017, 0.006, bone, 5),
          limb(mid, [side * 0.17, 0.37, 0.09], 0.013, 0.004, bone, 4),
          limb(top, [side * 0.29, 0.53, -0.07], 0.011, 0.003, bone, 4),
        );
      }
    }
    this.joint(this.pose, f.neck, 'head', 0, 0, parts);
  }

  /**
   * Builds the tail on a joint that sways.
   *
   * @param f The body's measures.
   */
  private tail(f: Frame): void {
    const at: Point = [0, f.bodyY + f.body[1] * 0.4, -f.body[2] * 0.98];
    // A cat and a dog carry their tails up.
    const up = this.species === 'cat' ? 0.9 : this.species === 'dog' ? 0.55 : this.species === 'deer' ? 0.3 : -0.5;
    const end: Point = [0, f.tail * up, -f.tail * (this.species === 'cat' ? 0.55 : 1)];
    const parts = [limb([0, 0, 0], end, f.tailWidth * 0.55, f.tailWidth, f.coat, 6)];
    parts.push(blob(end, [f.tailWidth, f.tailWidth, f.tailWidth * 1.4], this.species === 'fox' || this.species === 'rabbit' || this.species === 'deer' ? '#f5efe6' : f.coat, 0));
    this.joint(this.pose, at, 'tail', 0, 0, parts);
  }

  /**
   * Builds a bird with wings that flap.
   *
   * @param coat Its color.
   */
  private bird(coat: string): void {
    this.mesh(this.pose, [
      blob([0, 0.18, 0], [0.11, 0.11, 0.24], shade(coat, -0.35)),
      blob([0, 0.14, 0.02], [0.095, 0.08, 0.2], '#c9b8a0'),
      limb([0, 0.21, 0.16], [0, 0.29, 0.28], 0.06, 0.045, coat),
      blob([0, 0.3, 0.3], [0.065, 0.065, 0.075], coat),
      spike([0, 0.29, 0.36], [0, 0.275, 0.47], 0.03, '#e8a020', 4),
      blob([0.055, 0.32, 0.33], [0.014, 0.014, 0.014], '#101010', 0),
      blob([-0.055, 0.32, 0.33], [0.014, 0.014, 0.014], '#101010', 0),
      spike([0, 0.18, -0.18], [0, 0.22, -0.42], 0.09, shade(coat, -0.5), 3),
    ]);
    for (const side of [-1, 1]) {
      this.joint(this.pose, [side * 0.09, 0.22, 0], 'wing', side < 0 ? 0 : 0.5, side < 0 ? 0 : 0.5, [
        slab([side * 0.19, 0, -0.01], [0.38, 0.025, 0.2], coat),
        slab([side * 0.47, 0, -0.06], [0.2, 0.018, 0.13], shade(coat, -0.45)),
      ]);
    }
  }

  /**
   * Builds a person, or the zombie that is one, on {@link PersonRig}'s joints.
   *
   * @param outfit What it wears.
   * @param color What recolors the jacket, or `null`.
   */
  private person(outfit: Outfit, color: string | null): void {
    const look = outfitLook(outfit);
    const rig = new PersonRig(color === null ? look : { ...look, top: color }, this.material);
    this.rig = rig;
    const scaled = new Group();
    scaled.scale.setScalar(PERSON_HEIGHT);
    scaled.add(rig.root);
    this.pose.add(scaled);
    const reaching = this.species === 'zombie';
    for (const [i, arm] of rig.arms.entries()) {
      arm.elbow.rotation.x = reaching ? -0.1 : -0.3;
      arm.shoulder.rotation.z = (i === 0 ? -1 : 1) * 0.12;
      this.tucks.set(arm.shoulder, arm.shoulder.rotation.z);
      this.joints.push({ role: 'arm', group: arm.shoulder, walk: i / 2, run: i / 2, base: reaching ? -1.45 : 0, swing: reaching ? 0.15 : 0.55 });
    }
    for (const [i, leg] of rig.legs.entries()) {
      const phase = i / 2;
      this.joints.push({ role: 'leg', group: leg.hip, walk: phase, run: phase }, { role: 'knee', group: leg.knee, walk: phase, run: phase });
    }
    this.joints.push({ role: 'head', group: rig.head, walk: 0, run: 0 });
  }

  /** Makes it flash, as a hit does. */
  hit(): void {
    this.flash = 0.12;
  }

  /**
   * Moves the joints for a frame.
   *
   * @param dt Seconds since the last frame.
   * @param speed Its ground speed in meters per second.
   * @param pace Its running speed.
   * @param time Seconds of game time.
   * @param dead Whether it is down, which topples it.
   * @returns Whether anything moved.
   */
  update(dt: number, speed: number, pace: number, time: number, dead: boolean): boolean {
    this.flash = Math.max(0, this.flash - dt);
    this.material.emissive.setRGB(this.flash * 5, this.flash * 1.5, this.flash * 1.5);
    // A person topples onto its back; a four-legged body onto its flank.
    const upright = this.rig !== null;
    if (dead) {
      if (this.fall >= 1) {
        return false;
      }
      this.fall = Math.min(1, this.fall + dt * 2.6);
      const eased = this.fall * this.fall;
      if (upright) {
        this.pose.rotation.x = (-Math.PI / 2) * eased;
      } else {
        this.pose.rotation.z = (Math.PI / 2) * eased;
      }
      // A body lying down rests on its side or back rather than sinking to its feet's height.
      this.pose.position.y = eased * this.flank();
      for (const { group, role } of this.joints) {
        if (upright && role === 'arm') {
          group.rotation.x = -2.6 * eased;
        } else if (role === 'head') {
          group.rotation.x = 0.5 * eased;
        } else if (role === 'leg') {
          group.rotation.z *= 0.9;
        }
      }
      return true;
    }
    if (this.fall > 0) {
      this.fall = 0;
      this.pose.rotation.set(0, 0, 0);
    }
    if (this.stance !== 'none' || this.shown !== 'none') {
      const changed = this.stance !== this.shown;
      this.shown = this.stance;
      this.hold(this.stance, time);
      // A held pose other than a cheer stands still; letting go of one hands back to the gait below.
      if (this.stance !== 'none') {
        return changed || this.stance === 'cheer';
      }
    }
    const running = speed > pace * 0.55;
    const moving = Math.min(1, speed / 0.6);
    const size = this.species === 'cat' ? 0.55 : this.species === 'rabbit' ? 0.5 : this.species === 'fox' || this.species === 'dog' ? 0.8 : this.species === 'bear' ? 1.6 : 1.2;
    this.stride = (this.stride + (dt * speed) / (size * (running ? 1.8 : 1))) % 1;
    const swing = (running ? 0.85 : 0.5) * moving;
    const hops = this.species === 'rabbit';
    for (const joint of this.joints) {
      const phase = 2 * Math.PI * (this.stride + (running || hops ? joint.run : joint.walk));
      const { group } = joint;
      switch (joint.role) {
        case 'leg':
          group.rotation.x = Math.sin(phase) * swing;
          break;
        case 'knee':
          group.rotation.x = Math.max(0, Math.cos(phase + Math.PI)) * swing * 1.3;
          break;
        case 'arm':
          group.rotation.x = (joint.base ?? 0) + Math.sin(2 * Math.PI * (this.stride + joint.walk)) * (joint.swing ?? 0.18) * moving + Math.sin(time * 2 + joint.walk * 6) * 0.06;
          break;
        case 'wing':
          group.rotation.z = (group.position.x < 0 ? -1 : 1) * Math.sin(time * 11) * 0.7;
          break;
        case 'head':
          // Standing, it lowers its head to the ground now and then.
          group.rotation.x = moving > 0.1 || upright ? Math.sin(phase * 2) * 0.05 : Math.max(0, Math.sin(time * 0.6 + this.object.id)) ** 3 * 1.1;
          break;
        case 'tail':
          group.rotation.y = Math.sin(time * 3 + this.object.id) * 0.25;
          break;
      }
    }
    this.pose.position.y = Math.abs(Math.sin(2 * Math.PI * this.stride)) * (hops ? 0.22 : running ? 0.09 : 0.025) * moving;
    this.pose.rotation.x = this.species === 'zombie' ? 0.07 : running ? (upright ? 0.12 : Math.sin(2 * Math.PI * this.stride) * 0.07) : 0;
    return true;
  }

  /**
   * Sets the joints and the body to a pose, or back to standing for `none`.
   *
   * @param stance The pose.
   * @param time Seconds of game time, which a cheer waves by.
   */
  private hold(stance: Stance, time: number): void {
    const upright = this.rig !== null;
    this.pose.rotation.set(0, 0, 0);
    this.pose.position.y = 0;
    if (stance === 'sit') {
      this.pose.position.y = upright ? -0.4 : -this.flank() * 0.5;
      this.pose.rotation.x = upright ? 0 : -0.45;
    } else if (stance === 'lie') {
      this.pose.position.y = this.flank();
      if (upright) {
        this.pose.rotation.x = -Math.PI / 2;
      } else {
        this.pose.rotation.z = Math.PI / 2;
      }
    } else if (stance === 'cheer') {
      this.pose.position.y = Math.abs(Math.sin(time * 6)) * 0.12;
    }
    for (const { group, role } of this.joints) {
      if (role === 'arm') {
        const side = this.tucks.get(group) ?? 0;
        group.rotation.x = stance === 'dive' ? -2.9 : stance === 'cheer' ? -2.7 + Math.sin(time * 9) * 0.25 : stance === 'sit' ? -0.6 : 0;
        group.rotation.z = stance === 'cheer' ? side * 4 : side;
      } else if (role === 'leg') {
        const hind = group.position.z < 0;
        group.rotation.x = stance === 'sit' ? (upright ? -1.5 : hind ? -1.1 : 0.45) : stance === 'dive' && !upright ? (hind ? 1 : -1.1) : 0;
      } else if (role === 'knee') {
        group.rotation.x = stance === 'sit' ? (upright ? 1.5 : 0.6) : 0;
      } else if (role === 'head') {
        group.rotation.x = !upright && stance === 'cheer' ? -0.4 : 0;
      }
    }
  }

  /**
   * How high its flank lies from its feet once on its side.
   *
   * @returns Meters.
   */
  private flank(): number {
    return { deer: 0.24, boar: 0.3, wolf: 0.2, fox: 0.13, bear: 0.46, rabbit: 0.13, bird: 0.1, zombie: 0.2, person: 0.2, cat: 0.1, dog: 0.17 }[this.species];
  }

  /** Frees its geometry and material. */
  dispose(): void {
    this.rig?.dispose();
    for (const geometry of this.geometries) {
      geometry.dispose();
    }
    this.material.dispose();
  }
}
