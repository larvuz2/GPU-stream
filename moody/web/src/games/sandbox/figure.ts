/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What every way of showing the character shares: the {@link Figure} each tier builds, the
 * {@link Motion} it is animated from, and the squash-and-stretch spring the code-animated tiers
 * use.
 *
 * A figure is built one unit tall with its feet at its origin, facing +z; the loop places it at
 * the simulation's position, turns it to the simulation's facing, and scales it to the `height`
 * knob, so a tier never needs to know where the player is or how tall it should be. Motion is
 * read from the simulation and handed to the figure each frame, and a figure only presents it:
 * nothing a figure does moves the player.
 * @module
 */
import { Material, Mesh, Texture, type Object3D } from 'three';
import type { CharacterTier } from '../bridge';

/** What the character is doing this frame, as a figure animates it. One object, rewritten every frame. */
export interface Motion {
  /** Seconds since the last frame. */
  dt: number;
  /** Ground speed in meters per second. */
  speed: number;
  /** Vertical speed in meters per second, up positive. */
  vy: number;
  /** The upward speed the last jump started with. */
  launchSpeed: number;
  /** Whether the character stands on something. */
  grounded: boolean;
  /** Whether a jump started since the last frame. */
  jumped: boolean;
  /** Whether the character landed since the last frame. */
  landed: boolean;
  /** How fast it was falling when it last landed. */
  landingSpeed: number;
  /** Whether a dash is under way. */
  dashing: boolean;
  /** The `walkSpeed` and `runSpeed` knobs. */
  walkSpeed: number;
  runSpeed: number;
  /** The `height` knob, in meters. */
  height: number;
  /** Where the character faces, in radians about y. */
  yaw: number;
  /** Where the camera looks, in radians about y. */
  cameraYaw: number;
  /** The character's speed toward the screen's right, in meters per second. */
  sideways: number;
}

/** One way of showing the character. */
export interface Figure {
  /** Which tier this is. */
  readonly tier: CharacterTier;
  /** The names of the clips it plays, empty unless rigged. */
  readonly clips: readonly string[];
  /** What is drawn: one unit tall, feet at the origin, facing +z. */
  readonly object: Object3D;
  /**
   * Turns a model so that it faces forward; the figures built in code already do.
   *
   * @param radians The turn about y.
   */
  face(radians: number): void;
  /**
   * Animates the figure for this frame.
   *
   * @param motion What the character is doing.
   */
  update(motion: Motion): void;
  /** Frees what the figure holds on the GPU. */
  dispose(): void;
}

/**
 * A springy squash and stretch: kicked by a jump or a landing, it overshoots and settles back,
 * which is what gives a figure animated in code its weight.
 */
export class Squash {
  /** How stretched the figure is: positive is taller and thinner, negative squashed. */
  amount = 0;
  /** How fast {@link Squash.amount} is changing. */
  private velocity = 0;

  /**
   * Kicks the spring.
   *
   * @param velocity How hard: positive stretches, negative squashes.
   */
  kick(velocity: number): void {
    this.velocity += velocity;
  }

  /**
   * Advances the spring.
   *
   * @param dt Seconds since the last frame.
   */
  update(dt: number): void {
    // Small steps keep a stiff spring stable on a slow frame.
    let left = Math.min(dt, 0.1);
    while (left > 0) {
      const h = Math.min(left, 1 / 120);
      this.velocity += (-260 * this.amount - 16 * this.velocity) * h;
      this.amount += this.velocity * h;
      left -= h;
    }
    this.amount = Math.max(-0.45, Math.min(0.45, this.amount));
  }

  /**
   * Scales an object by the spring, keeping its volume about the same.
   *
   * @param target The object to scale.
   */
  apply(target: Object3D): void {
    const s = this.amount;
    target.scale.set(1 - s * 0.5, 1 + s, 1 - s * 0.5);
  }
}

/**
 * Whether an object is a mesh.
 *
 * @param value The object to check.
 * @returns `true` for a {@link Mesh}.
 */
export function isMesh(value: unknown): value is Mesh {
  return value instanceof Mesh;
}

/**
 * Whether a value is a texture.
 *
 * @param value The value to check, such as one of a material's fields.
 * @returns `true` for a {@link Texture}.
 */
export function isTexture(value: unknown): value is Texture {
  return value instanceof Texture;
}

/**
 * Frees every geometry, material, and texture under an object, closing the image bitmap behind a
 * texture, which the browser would otherwise keep until the page is collected.
 *
 * @param root The object.
 */
export function disposeTree(root: Object3D): void {
  root.traverse((node) => {
    if (!isMesh(node)) {
      return;
    }
    node.geometry.dispose();
    const materials: unknown[] = Array.isArray(node.material) ? node.material : [node.material];
    for (const material of materials) {
      if (!(material instanceof Material)) {
        continue;
      }
      const values: unknown[] = Object.values(material);
      for (const value of values) {
        if (isTexture(value)) {
          if (value.image instanceof ImageBitmap) {
            value.image.close();
          }
          value.dispose();
        }
      }
      material.dispose();
    }
  });
}
