/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The stand-in: the figure every game starts with, built and animated in code, so the game plays
 * at its first frame before any character exists.
 *
 * A rounded body, a head with two eyes (which show where it faces), and arms and legs that swing
 * from their joints. The walk is driven by distance, not time: the limbs' phase advances with the
 * ground covered, so the feet keep pace at any speed. It leans into speed, tucks its legs and
 * raises its arms in the air, and squashes and stretches on jumps and landings.
 * @module
 */
import { CapsuleGeometry, Group, Mesh, MeshLambertMaterial, SphereGeometry, type Object3D } from 'three';
import type { CharacterTier } from '../bridge';
import { disposeTree, Squash, type Figure, type Motion } from './figure';

/** How far the figure travels per full cycle of its limbs, in body heights. */
const STRIDE = 1.1;

/**
 * Builds a limb that swings from its top: a capsule hanging below a pivot.
 *
 * @param radius The limb's thickness.
 * @param length The limb's length, ends included.
 * @param material Its material.
 * @returns The pivot, whose x rotation swings the limb.
 */
function limb(radius: number, length: number, material: MeshLambertMaterial): Group {
  const pivot = new Group();
  const mesh = new Mesh(new CapsuleGeometry(radius, length - 2 * radius, 4, 10), material);
  mesh.position.y = -length / 2;
  pivot.add(mesh);
  return pivot;
}

/** The figure built in code. */
export class StandIn implements Figure {
  readonly tier: CharacterTier = 'stand-in';
  readonly clips: readonly string[] = [];
  readonly object: Object3D;
  /** The part that squashes and leans, above the feet. */
  private readonly body: Group;
  private readonly legs: [Group, Group];
  private readonly arms: [Group, Group];
  /** The limbs' cycle, advanced by distance. */
  private phase = 0;
  /** How much of the walk shows, eased in and out with speed. */
  private stride = 0;
  /** How much of the jump pose shows. */
  private air = 0;
  private readonly squash = new Squash();

  /** Builds the figure. */
  constructor() {
    const skin = new MeshLambertMaterial({ color: 0xf39a7b });
    const limbs = new MeshLambertMaterial({ color: 0xd9775d });
    const dark = new MeshLambertMaterial({ color: 0x2d3340 });
    this.object = new Group();
    this.body = new Group();
    this.object.add(this.body);

    const torso = new Mesh(new CapsuleGeometry(0.17, 0.22, 6, 16), skin);
    torso.position.y = 0.6;
    const head = new Mesh(new SphereGeometry(0.15, 20, 14), skin);
    head.position.y = 0.86;
    const eyeGeometry = new SphereGeometry(0.024, 10, 8);
    for (const side of [-1, 1]) {
      const eye = new Mesh(eyeGeometry, dark);
      eye.position.set(side * 0.055, 0.885, 0.135);
      eye.scale.set(1, 1.35, 0.6);
      this.body.add(eye);
    }
    this.body.add(torso, head);

    const legLeft = limb(0.055, 0.36, limbs);
    const legRight = limb(0.055, 0.36, limbs);
    legLeft.position.set(0.075, 0.38, 0);
    legRight.position.set(-0.075, 0.38, 0);
    const armLeft = limb(0.042, 0.3, limbs);
    const armRight = limb(0.042, 0.3, limbs);
    armLeft.position.set(0.2, 0.7, 0);
    armRight.position.set(-0.2, 0.7, 0);
    armLeft.rotation.z = 0.18;
    armRight.rotation.z = -0.18;
    this.legs = [legLeft, legRight];
    this.arms = [armLeft, armRight];
    this.body.add(legLeft, legRight, armLeft, armRight);
    this.body.traverse((node) => {
      node.castShadow = false;
    });
  }

  /** The stand-in is built facing forward. */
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
      this.squash.kick(3.2);
    }
    if (motion.landed) {
      this.squash.kick(-Math.min(6, 0.5 + motion.landingSpeed * 0.32));
    }
    this.squash.update(dt);
    this.squash.apply(this.body);

    const run = Math.min(1, motion.speed / Math.max(0.5, motion.runSpeed));
    const ease = 1 - Math.exp(-dt * 10);
    this.stride += ((motion.grounded ? Math.min(1, motion.speed / 1.2) : 0) - this.stride) * ease;
    this.air += ((motion.grounded ? 0 : 1) - this.air) * ease;
    this.phase += (motion.speed * dt * 2 * Math.PI) / (STRIDE * motion.height);

    const swing = Math.sin(this.phase) * (0.45 + 0.4 * run) * this.stride;
    const [legLeft, legRight] = this.legs;
    const [armLeft, armRight] = this.arms;
    legLeft.rotation.x = swing - 0.55 * this.air;
    legRight.rotation.x = -swing + 0.35 * this.air;
    armLeft.rotation.x = -swing * 0.9 - 0.4 * this.air;
    armRight.rotation.x = swing * 0.9 - 0.4 * this.air;
    armLeft.rotation.z = 0.18 + 1.6 * this.air;
    armRight.rotation.z = -0.18 - 1.6 * this.air;
    const bob = Math.abs(Math.cos(this.phase)) * 0.035 * this.stride;
    const breathe = Math.sin(performance.now() / 600) * 0.004 * (1 - this.stride);
    this.body.position.y = bob + breathe;
    this.body.rotation.x = 0.12 * run * this.stride + (motion.dashing ? 0.25 : 0);
  }

  /** Frees the figure's geometry and materials. */
  dispose(): void {
    disposeTree(this.object);
  }
}
