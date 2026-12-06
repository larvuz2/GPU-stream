/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The third-person camera: it orbits the character at a distance and follows it, eased.
 *
 * The player turns it (mouse or touch drag, a gamepad's right stick); it never turns on its own.
 * It looks at a point above the character's feet and sits behind that point on an arm, both
 * scaled with the character's height (`height` against its default, which the `cameraDistance`
 * and `cameraHeight` knobs are meant for), so a giant or a tiny character keeps the same framing.
 * The point follows the character with exponential easing,
 * slower vertically so a jump does not jolt the view, and the drag's angles are eased a little so
 * the view never steps. The arm is shortened where it would pass into a block or under the floor,
 * found by sampling the world's height field, and the floating things above it, along it: it pulls in at once and lets out slowly,
 * so the character is never hidden and the camera never pumps. Nothing here allocates per frame.
 * @module
 */
import { PerspectiveCamera } from 'three';
import { wrapAngle } from './sim';
import { DEFAULTS, type Tuning } from './tuning';
import { nearFloating, supportHeight, type World } from './world';

/** How far the camera may look down on the character, in radians above the horizontal. */
const PITCH_MAX = 1.25;
/** How far it may look up at the character, in radians below the horizontal. */
const PITCH_MIN = -0.35;
/** How close to a surface the arm stays, in meters. */
const CLEARANCE = 0.3;
/** How many points along the arm are checked against the world. */
const ARM_SAMPLES = 16;

/**
 * The vertical field of view for a view's shape: 55 degrees on a wide screen, opened up on a tall
 * one (a phone held upright) so that it still sees about as wide as it would see at 4:3, up to a
 * limit past which the picture would bend.
 *
 * @param aspect The view's width over its height.
 * @returns The vertical field of view in degrees.
 */
function fieldOfView(aspect: number): number {
  const wide = (2 * Math.atan(Math.tan((55 * Math.PI) / 360) * (4 / 3) / Math.max(0.1, aspect)) * 180) / Math.PI;
  return Math.min(80, Math.max(55, wide));
}

/** The orbiting follow camera. */
export class OrbitCamera {
  /** The camera three draws with. */
  readonly camera: PerspectiveCamera;
  /** Where the camera looks, in radians about y: 0 looks along +z. */
  yaw = 0;
  /** How far above the horizontal it looks down, in radians. */
  pitch = 0.3;
  /** The angles the player asked for, which {@link OrbitCamera.yaw} and {@link OrbitCamera.pitch} ease toward. */
  private wantYaw = 0;
  private wantPitch = 0.3;
  /** The eased point it looks at. */
  private lookX = 0;
  private lookY = 0;
  private lookZ = 0;
  /** The arm's current length, shortened by what is behind the character. */
  private arm = 0;
  /** Whether the next update jumps straight to the character instead of easing. */
  private cut = true;

  /**
   * Makes the camera.
   *
   * @param aspect The view's width over its height.
   */
  constructor(aspect: number) {
    this.camera = new PerspectiveCamera(fieldOfView(aspect), aspect, 0.1, 600);
  }

  /**
   * Turns the camera.
   *
   * @param yaw Radians to turn about the character; positive turns the view to the left.
   * @param pitch Radians to tilt; positive looks further down.
   */
  turn(yaw: number, pitch: number): void {
    this.wantYaw += yaw;
    this.wantPitch = Math.min(PITCH_MAX, Math.max(PITCH_MIN, this.wantPitch + pitch));
  }

  /** Makes the next update cut to the character, after a respawn. */
  snap(): void {
    this.cut = true;
  }

  /**
   * Moves the camera after the character, eased.
   *
   * @param dt Seconds since the last frame.
   * @param x The character's x.
   * @param y The height of its feet.
   * @param z The character's z.
   * @param tuning The knobs (`height`, `cameraDistance`, `cameraHeight`).
   * @param world The playground, which the arm keeps out of.
   */
  update(dt: number, x: number, y: number, z: number, tuning: Tuning, world: World): void {
    const scale = Math.min(4, Math.max(0.4, tuning.height / DEFAULTS.height));
    // A player falling off the floor is watched from above rather than followed down into the void.
    const targetY = Math.max(y, world.floorTop - 1.5) + tuning.cameraHeight * scale;
    const distance = tuning.cameraDistance * scale;
    if (this.cut) {
      this.lookX = x;
      this.lookY = targetY;
      this.lookZ = z;
      this.yaw = this.wantYaw;
      this.pitch = this.wantPitch;
      this.arm = distance;
      this.cut = false;
    } else {
      const flat = 1 - Math.exp(-dt * 14);
      const rise = 1 - Math.exp(-dt * 6);
      const turn = 1 - Math.exp(-dt * 22);
      this.lookX += (x - this.lookX) * flat;
      this.lookZ += (z - this.lookZ) * flat;
      this.lookY += (targetY - this.lookY) * rise;
      this.yaw += wrapAngle(this.wantYaw - this.yaw) * turn;
      this.pitch += (this.wantPitch - this.pitch) * turn;
    }

    const backX = -Math.sin(this.yaw) * Math.cos(this.pitch);
    const backY = Math.sin(this.pitch);
    const backZ = -Math.cos(this.yaw) * Math.cos(this.pitch);
    const reach = this.clearArm(world, backX, backY, backZ, distance);
    if (reach < this.arm) {
      this.arm = reach;
    } else {
      this.arm += (reach - this.arm) * (1 - Math.exp(-dt * 3));
    }

    const camX = this.lookX + backX * this.arm;
    const camZ = this.lookZ + backZ * this.arm;
    const ground = supportHeight(world, camX, camZ, 0, this.lookY);
    const camY = Math.max(this.lookY + backY * this.arm, ground + CLEARANCE);
    this.camera.position.set(camX, camY, camZ);
    this.camera.lookAt(this.lookX, this.lookY, this.lookZ);
  }

  /**
   * How long the arm can be before it meets a surface.
   *
   * @param world The playground.
   * @param backX The arm's direction, x.
   * @param backY The arm's direction, y.
   * @param backZ The arm's direction, z.
   * @param distance The arm's full length.
   * @returns The length up to the first point that would be inside or too close above a surface.
   */
  private clearArm(world: World, backX: number, backY: number, backZ: number, distance: number): number {
    for (let i = 1; i <= ARM_SAMPLES; i += 1) {
      const along = (distance * i) / ARM_SAMPLES;
      const px = this.lookX + backX * along;
      const py = this.lookY + backY * along;
      const pz = this.lookZ + backZ * along;
      // Low ground under the arm is fine (the camera rises over it); a block standing taller than
      // the arm at that point is not.
      if (
        (supportHeight(world, px, pz, CLEARANCE, py + CLEARANCE) > py - CLEARANCE &&
          supportHeight(world, px, pz, 0, this.lookY) > this.lookY - 0.2) ||
        nearFloating(world, px, py, pz, CLEARANCE)
      ) {
        return Math.max(0.6, (distance * (i - 1)) / ARM_SAMPLES);
      }
    }
    return distance;
  }

  /**
   * Fits the camera to a new view size.
   *
   * @param aspect The view's width over its height.
   */
  resize(aspect: number): void {
    this.camera.aspect = aspect;
    this.camera.fov = fieldOfView(aspect);
    this.camera.updateProjectionMatrix();
  }
}
