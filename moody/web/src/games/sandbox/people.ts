/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The people the game makes by code: the player's own figure until a character is built, and the
 * `person` and `zombie` things.
 *
 * A {@link PersonRig} is one unit tall, stands on y 0, and faces +z, so its right side is -x. It is
 * built from a {@link PersonLook} (an outfit of `world.outfits` and what a game changes of it): a
 * head with a face, hair, and a hat, a jacket with a collar and pockets, a belt, trousers, boots,
 * and arms with elbows and hands. Its groups are the joints a gait swings. A hand is placed on a
 * point with {@link PersonRig.reach}, a two-bone solve, which is how both hands hold a weapon
 * wherever it sits.
 *
 * {@link PersonFigure} is the rig as the character's figure. Its walk is driven by distance, not
 * time, so the feet keep pace at any speed; it leans into speed, tucks its legs in the air, and
 * squashes on jumps and landings. While it holds something, its upper body turns side-on and its
 * hands stay on the grips; otherwise its arms swing.
 * @module
 */
import { Group, Mesh, MeshLambertMaterial, Quaternion, Vector3, type BufferGeometry, type Object3D } from 'three';
import type { CharacterTier } from '../bridge';
import { blob, limb, merged, shade, slab, spike } from './art';
import { Squash, type Figure, type Motion } from './figure';
import { type OUTFITS, type PersonLook } from './things';

/** An outfit's name. */
export type Outfit = (typeof OUTFITS)[number];

/** How long the upper arm and the forearm with the hand are. */
const UPPER_ARM = 0.18;
const FORE_ARM = 0.185;
/** Where the upper body pivots, and where a shoulder sits above it. */
const HIPS = 0.47;
const SHOULDER = 0.3;
/** How far the figure travels per full cycle of its limbs, in body heights. */
const STRIDE = 1.1;
/** How far the upper body turns side-on while both hands, or one, hold something, in radians. */
const TURN_BOTH = -0.65;
const TURN_ONE = -0.3;
/** Straight down, the way a limb is built. */
const DOWN = new Vector3(0, -1, 0);

/** An arm's joints. */
export interface Arm {
  shoulder: Group;
  elbow: Group;
}

/** A leg's joints. */
export interface Leg {
  hip: Group;
  knee: Group;
}

/** A person's body and joints. */
export class PersonRig {
  /** One unit tall, feet at the origin, facing +z. */
  readonly root = new Group();
  /** Everything above the hips, which turns and leans. */
  readonly upper = new Group();
  /** The head, on the neck. */
  readonly head = new Group();
  /** The right arm, then the left. */
  readonly arms: [Arm, Arm];
  /** The right leg, then the left. */
  readonly legs: [Leg, Leg];
  /** Half the shoulders' width. */
  private readonly shoulderX: number;
  private readonly geometries: BufferGeometry[] = [];

  /**
   * Builds the body.
   *
   * @param look How it looks.
   * @param material What every part is made of; it takes vertex colors.
   */
  constructor(look: PersonLook, material: MeshLambertMaterial) {
    const w = look.build === 'slim' ? 0.88 : look.build === 'sturdy' ? 1.18 : 1;
    this.shoulderX = 0.137 * w;
    const add = (group: Group, parts: BufferGeometry[]): void => {
      const geometry = merged(parts);
      this.geometries.push(geometry);
      const mesh = new Mesh(geometry, material);
      mesh.castShadow = true;
      group.add(mesh);
    };
    const joint = (parent: Group, x: number, y: number, z = 0): Group => {
      const group = new Group();
      group.position.set(x, y, z);
      parent.add(group);
      return group;
    };
    const { top, trousers, boots, skin } = look;
    const dark = shade(trousers, -0.4);
    this.upper.position.y = HIPS;
    this.root.add(this.upper);

    const leg = (side: number): Leg => {
      const hip = joint(this.root, side * 0.064 * w, HIPS);
      add(hip, [limb([0, 0, 0], [0, -0.22, 0], 0.066 * w, 0.049 * w, trousers, 7)]);
      const knee = joint(hip, 0, -0.22);
      add(knee, [
        limb([0, 0, 0], [0, -0.18, 0], 0.049 * w, 0.038 * w, trousers, 7),
        limb([0, -0.14, 0], [0, -0.22, 0], 0.049 * w, 0.047 * w, boots, 7),
        slab([0, -0.225, 0.022], [0.09 * w, 0.052, 0.145], boots),
      ]);
      return { hip, knee };
    };
    this.legs = [leg(-1), leg(1)];

    add(this.upper, [
      slab([0, 0.01, 0], [0.19 * w, 0.08, 0.12], trousers),
      slab([0, 0.058, 0], [0.205 * w, 0.028, 0.135], dark),
      slab([0, 0.058, 0.07], [0.03, 0.024, 0.008], '#c9a24a'),
      limb([0, 0.06, 0], [0, 0.25, 0], 0.108 * w, 0.128 * w, top, 8).scale(1, 1, 0.7),
      blob([0, 0.255, 0], [0.128 * w, 0.085, 0.082], top),
      blob([this.shoulderX * 0.9, SHOULDER - 0.012, 0], [0.043 * w, 0.042, 0.048], top),
      blob([-this.shoulderX * 0.9, SHOULDER - 0.012, 0], [0.043 * w, 0.042, 0.048], top),
      slab([0, 0.19, 0.075 * w], [0.014, 0.24, 0.012], shade(top, -0.35)),
      slab([0.058 * w, 0.14, 0.07 * w], [0.05, 0.05, 0.016], shade(top, -0.2)),
      slab([-0.058 * w, 0.14, 0.07 * w], [0.05, 0.05, 0.016], shade(top, -0.2)),
      slab([0, 0.33, 0.035], [0.095, 0.028, 0.05], shade(top, 0.18)),
      limb([0, 0.31, 0], [0, 0.375, 0], 0.033, 0.03, skin, 7),
    ]);

    this.head.position.y = 0.36;
    this.upper.add(this.head);
    add(this.head, headParts(look).map((part) => part.scale(1.1, 1.1, 1.1)));

    const arm = (side: number): Arm => {
      const shoulder = joint(this.upper, side * this.shoulderX, SHOULDER);
      add(shoulder, [limb([0, 0, 0], [0, -UPPER_ARM, 0], 0.045 * w, 0.035 * w, top, 7)]);
      const elbow = joint(shoulder, 0, -UPPER_ARM);
      add(elbow, [
        limb([0, 0, 0], [0, -0.155, 0], 0.036 * w, 0.029 * w, top, 7),
        limb([0, -0.135, 0], [0, -0.155, 0], 0.033 * w, 0.033 * w, shade(top, -0.3), 7),
        blob([0, -0.182, 0.004], [0.025, 0.033, 0.029], skin),
        limb([-side * 0.014, -0.17, 0.016], [-side * 0.02, -0.195, 0.034], 0.01, 0.008, skin, 5),
      ]);
      return { shoulder, elbow };
    };
    this.arms = [arm(-1), arm(1)];
  }

  /**
   * Puts an arm's hand on a point, bending the elbow down and outward; a point out of reach is
   * pointed at with a straight arm.
   *
   * @param side 0 for the right arm, 1 for the left.
   * @param target The point, in {@link PersonRig.root}'s coordinates.
   */
  reach(side: 0 | 1, target: Vector3): void {
    const { shoulder, elbow } = this.arms[side];
    const local = target.clone().sub(this.upper.position).applyQuaternion(this.upper.quaternion.clone().invert()).sub(shoulder.position);
    const length = Math.min(UPPER_ARM + FORE_ARM - 1e-3, Math.max(Math.abs(UPPER_ARM - FORE_ARM) + 1e-3, local.length()));
    const way = local.clone().normalize();
    const pole = new Vector3(side === 0 ? -0.7 : 0.7, -1, -0.3);
    const bend = pole.addScaledVector(way, -pole.dot(way)).normalize();
    const cos = Math.min(1, Math.max(-1, (UPPER_ARM ** 2 + length ** 2 - FORE_ARM ** 2) / (2 * UPPER_ARM * length)));
    const upper = way.clone().multiplyScalar(cos).addScaledVector(bend, Math.sqrt(1 - cos * cos));
    shoulder.quaternion.setFromUnitVectors(DOWN, upper);
    const fore = way.multiplyScalar(length).addScaledVector(upper, -UPPER_ARM).normalize();
    elbow.quaternion.setFromUnitVectors(DOWN, fore.applyQuaternion(shoulder.quaternion.clone().invert()));
  }

  /** Frees the body's geometry; its material is its owner's. */
  dispose(): void {
    for (const geometry of this.geometries) {
      geometry.dispose();
    }
  }
}

/**
 * The head: skull, face, hair, and hat, placed from the neck's joint.
 *
 * @param look How the person looks.
 * @returns Its parts.
 */
function headParts(look: PersonLook): BufferGeometry[] {
  const { skin, hair, hairColor, hat, hatColor } = look;
  if (look.face === 'robot') {
    return [
      slab([0, 0.075, 0], [0.14, 0.13, 0.12], skin),
      slab([0, 0.085, 0.062], [0.115, 0.038, 0.008], '#3df2ff'),
      slab([0, 0.035, 0.062], [0.06, 0.012, 0.008], '#20242a'),
      limb([0, 0.14, 0], [0, 0.19, 0], 0.005, 0.005, '#2b2f36', 5),
      blob([0, 0.195, 0], [0.014, 0.014, 0.014], '#ff5a3c', 0),
    ];
  }
  const zombie = look.face === 'zombie';
  const parts = [blob([0, 0.075, 0], [0.068, 0.08, 0.07], skin)];
  for (const side of [-1, 1]) {
    parts.push(
      blob([side * 0.025, 0.083, 0.064], [0.012, 0.012, 0.008], zombie ? '#ffe93a' : '#f7f4ef', 0),
      blob([side * 0.024, 0.083, 0.071], [0.006, 0.007, 0.004], '#1c1714', 0),
      slab([side * 0.026, 0.102, 0.065], [0.028, 0.007, 0.01], shade(hairColor, -0.2)),
      blob([side * 0.068, 0.072, -0.002], [0.012, 0.02, 0.014], skin, 0),
    );
  }
  parts.push(
    spike([0, 0.068, 0.064], [0, 0.058, 0.088], 0.012, shade(skin, -0.08), 4),
    slab([0, 0.038, 0.064], zombie ? [0.04, 0.018, 0.012] : [0.03, 0.006, 0.01], zombie ? '#2a0e10' : shade(skin, -0.4)),
  );
  if (hair !== 'none') {
    parts.push(blob([0, 0.104, -0.014], [0.074, 0.062, 0.073], hairColor));
    if (hair === 'long') {
      parts.push(slab([0, 0.042, -0.05], [0.135, 0.13, 0.05], hairColor));
    } else if (hair === 'bun') {
      parts.push(blob([0, 0.075, -0.09], [0.036, 0.036, 0.034], hairColor));
    }
  }
  switch (hat) {
    case 'cap':
      parts.push(blob([0, 0.132, -0.004], [0.076, 0.04, 0.078], hatColor), slab([0, 0.123, 0.082], [0.088, 0.01, 0.062], hatColor));
      break;
    case 'brim':
      parts.push(
        limb([0, 0.124, 0], [0, 0.134, 0], 0.126, 0.122, hatColor, 12),
        limb([0, 0.13, 0], [0, 0.19, 0], 0.074, 0.058, hatColor, 10),
        limb([0, 0.134, 0], [0, 0.15, 0], 0.076, 0.072, shade(hatColor, -0.45), 10),
      );
      break;
    case 'helmet':
      parts.push(blob([0, 0.118, -0.008], [0.098, 0.07, 0.1], hatColor), limb([0, 0.1, -0.008], [0, 0.116, -0.008], 0.108, 0.1, shade(hatColor, -0.3), 12));
      break;
    case 'beret':
      parts.push(blob([0.014, 0.146, -0.004], [0.084, 0.028, 0.08], hatColor), limb([0, 0.126, 0], [0, 0.14, 0], 0.07, 0.072, shade(hatColor, -0.35), 10));
      break;
    case 'hood':
      parts.push(blob([0, 0.09, -0.028], [0.092, 0.098, 0.084], hatColor));
      break;
    case 'none':
      break;
  }
  return parts;
}

/** A person as the character's figure. */
export class PersonFigure implements Figure {
  readonly tier: CharacterTier = 'stand-in';
  readonly clips: readonly string[] = [];
  readonly object: Object3D = new Group();
  /** The part that squashes, above the feet. */
  private readonly body = new Group();
  private readonly material = new MeshLambertMaterial({ vertexColors: true, flatShading: true });
  private rig: PersonRig;
  /** The look shown, as text, so an unchanged one rebuilds nothing. */
  private shown: string;
  /** Where the right and the left hand hold, or `null` for a free arm. */
  private grips: readonly [Vector3 | null, Vector3 | null] = [null, null];
  /** The limbs' cycle, advanced by distance. */
  private phase = 0;
  /** How much of the walk shows, eased in and out with speed. */
  private stride = 0;
  /** How much of the jump pose shows. */
  private air = 0;
  private readonly squash = new Squash();
  private readonly turn = new Quaternion();

  /**
   * Builds the figure.
   *
   * @param look How it looks.
   */
  constructor(look: PersonLook) {
    this.shown = JSON.stringify(look);
    this.rig = new PersonRig(look, this.material);
    this.body.add(this.rig.root);
    this.object.add(this.body);
  }

  /**
   * Changes how the figure looks.
   *
   * @param look The new look.
   * @returns Whether it was rebuilt.
   */
  dress(look: PersonLook): boolean {
    const text = JSON.stringify(look);
    if (text === this.shown) {
      return false;
    }
    this.shown = text;
    this.rig.dispose();
    this.body.remove(this.rig.root);
    this.rig = new PersonRig(look, this.material);
    this.body.add(this.rig.root);
    return true;
  }

  /**
   * Keeps the hands on what is held.
   *
   * @param right Where the right hand holds, in the figure's coordinates, or `null`.
   * @param left Where the left hand holds, or `null`.
   */
  hold(right: Vector3 | null, left: Vector3 | null): void {
    this.grips = [right, left];
  }

  /** It is built facing forward. */
  face(): void {
    // Nothing to turn.
  }

  /**
   * Animates the figure.
   *
   * @param motion What the character is doing.
   */
  update(motion: Motion): void {
    const { dt } = motion;
    if (motion.jumped) {
      this.squash.kick(2.4);
    }
    if (motion.landed) {
      this.squash.kick(-Math.min(4.5, 0.4 + motion.landingSpeed * 0.25));
    }
    this.squash.update(dt);
    this.squash.apply(this.body);

    const run = Math.min(1, motion.speed / Math.max(0.5, motion.runSpeed));
    const ease = 1 - Math.exp(-dt * 10);
    this.stride += ((motion.grounded ? Math.min(1, motion.speed / 1.2) : 0) - this.stride) * ease;
    this.air += ((motion.grounded ? 0 : 1) - this.air) * ease;
    this.phase += (motion.speed * dt * 2 * Math.PI) / (STRIDE * motion.height);

    const { rig } = this;
    const swing = Math.sin(this.phase) * (0.42 + 0.4 * run) * this.stride;
    for (const [i, leg] of rig.legs.entries()) {
      const way = i === 0 ? 1 : -1;
      leg.hip.rotation.x = -way * swing - (i === 0 ? 0.55 : -0.35) * this.air;
      leg.knee.rotation.x = Math.max(0, way * Math.cos(this.phase)) * (0.5 + 0.7 * run) * this.stride + 0.7 * this.air;
    }
    const bob = Math.abs(Math.cos(this.phase)) * 0.028 * this.stride;
    const breathe = Math.sin(performance.now() / 600) * 0.003 * (1 - this.stride);
    rig.root.position.y = bob + breathe;
    const [right, left] = this.grips;
    const turn = right !== null && left !== null ? TURN_BOTH : right !== null || left !== null ? TURN_ONE : 0;
    this.turn.setFromAxisAngle(new Vector3(0, 1, 0), turn);
    rig.upper.quaternion.slerp(this.turn, ease);
    rig.upper.rotation.x = 0.14 * run * this.stride + (motion.dashing ? 0.25 : 0);
    rig.head.rotation.y = -rig.upper.rotation.y;
    for (const [i, arm] of rig.arms.entries()) {
      const side = i === 0 ? 0 : 1;
      const grip = this.grips[side];
      if (grip !== null) {
        rig.reach(side, grip.clone().sub(rig.root.position));
        continue;
      }
      const way = i === 0 ? -1 : 1;
      arm.shoulder.rotation.set(-way * swing * 0.9 - 0.4 * this.air, 0, way * (0.12 + 1.4 * this.air));
      arm.elbow.rotation.set(-0.25 - 0.5 * run * this.stride, 0, 0);
    }
  }

  /** Frees the figure's geometry and material. */
  dispose(): void {
    this.rig.dispose();
    this.material.dispose();
  }
}
