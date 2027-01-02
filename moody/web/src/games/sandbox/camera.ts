/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The camera: it follows the character from behind (`third`), from over its right shoulder
 * (`shoulder`), or from its eyes (`first`), eased; or it looks at the world flat (`flat`), for a
 * game seen from above, from the side, or as a still scene: it looks along -z with a narrow lens, so
 * +x is right on the screen, at an angle down, from however far shows the asked meters across on
 * this screen's shape. It follows the character where one moves, else holds its center.
 *
 * The player turns it (mouse or touch drag, a gamepad's right stick); it never turns on its own.
 * It looks at a point above the character's feet and sits behind that point on an arm, both
 * scaled with the character's height (`height` against its default, which the `cameraDistance`
 * and `cameraHeight` knobs are meant for), so a giant or a tiny character keeps the same framing.
 * The point follows the character with exponential easing,
 * slower vertically so a jump does not jolt the view, and the drag's angles are eased a little so
 * the view never steps. The arm is shortened where it would pass into a block or under the floor,
 * found by sampling the world's height field, and the floating things above it, along it: it pulls in at once and lets out slowly,
 * so the character is never hidden and the camera never pumps. From the eyes there is no arm: the
 * camera stands at the head and looks along the angles. Zoom narrows the field of view. A script
 * may have it look at something for a moment, or shake. Nothing here allocates per frame.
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
/** Where the camera sits. */
export type Perspective = 'third' | 'shoulder' | 'first' | 'flat';

/** What a flat view shows. */
export interface Framing {
  /**
   * Meters that must show whatever the screen's shape: across the screen's shorter side, or
   * `[across, up]`, both of them, where up is the depth seen from above and the height seen side on.
   */
  span: number | readonly [number, number];
  /** How far down it looks, in degrees. */
  angle: number;
  /** What it looks at where it follows nothing, `[x, y, z]`. */
  center: readonly [number, number, number];
  /** Whether it follows the character. */
  follows: boolean;
}
/** How far the view tilts down and up, from the eyes. */
const EYES_PITCH = 1.35;
/** The height of the eyes, as a share of the character's. */
const EYES = 0.93;
/** The arm over the shoulder, and how far right of the character it looks, in meters for the default height. */
const SHOULDER_ARM = 3.2;
const SHOULDER_SIDE = 0.65;
/** How near the camera still draws, in meters. */
const NEAR = 0.08;

/** A flat view's near plane, as a share of how far it stands. */
const FLAT_NEAR = 0.3;

/** A flat view tilted this far down or more, in radians, sees depth up the screen; less, height. */
const FROM_ABOVE = Math.PI / 4;
/** How much of a `[across, up]` view is left around what must be seen. */
const MARGIN = 1.04;

/** The vertical field of view of a flat view, narrow so that depth hardly distorts a board. */
const FLAT_FOV = 30;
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
  /** Where the camera sits. */
  private seat: Perspective = 'third';
  /** The field of view unzoomed. */
  private baseFov: number;
  /** What a flat view shows. */
  private framing: Framing = { span: 16, angle: 75, center: [0, 0, 0], follows: false };

  /**
   * Makes the camera.
   *
   * @param aspect The view's width over its height.
   */
  constructor(aspect: number) {
    this.baseFov = fieldOfView(aspect);
    this.camera = new PerspectiveCamera(this.baseFov, aspect, NEAR, 600);
  }

  /**
   * Looks at the world flat.
   *
   * @param framing What to show.
   */
  lay(framing: Framing): void {
    this.framing = framing;
    this.seat = 'flat';
    this.yaw = Math.PI;
    this.wantYaw = Math.PI;
    this.pitch = (framing.angle * Math.PI) / 180;
    this.wantPitch = this.pitch;
    this.cut = true;
    this.fit();
  }

  /** The shares of the screen's height covered at the top and at the bottom, which a flat view keeps clear of. */
  private above = 0;
  private below = 0;
  /** What it is held looking at and for how many more seconds, and how it shakes. */
  private held: { x: number; y: number; z: number; left: number } | null = null;
  private shaking = { strength: 0, left: 0, seconds: 1 };

  /**
   * How far a flat view stands from what it looks at; 0 for the others.
   *
   * One number fits the shorter side of what the chips at the top and the words and buttons at the
   * bottom leave free. For `[across, up]` it is the farther of what the width needs and what the free
   * height needs, plus how much nearer than the middle the tilted picture's front edge comes.
   */
  get distance(): number {
    if (this.seat !== 'flat') {
      return 0;
    }
    const half = Math.tan((FLAT_FOV * Math.PI) / 360);
    const { span } = this.framing;
    const free = 1 - this.above - this.below;
    if (typeof span === 'number') {
      return span / 2 / (half * Math.min(free, this.camera.aspect));
    }
    const [across, up] = span;
    const pitch = (this.framing.angle * Math.PI) / 180;
    const steep = pitch >= FROM_ABOVE;
    const tall = up * (steep ? Math.sin(pitch) : Math.cos(pitch));
    const nearer = steep ? (up / 2) * Math.cos(pitch) : 0;
    return (Math.max(across / 2 / (half * this.camera.aspect), tall / 2 / (half * free)) * MARGIN) + nearer;
  }

  /**
   * Sets the lens the seat calls for.
   *
   * A flat view stands far off, so its near plane moves out with it: depth keeps enough precision
   * there to tell a tile's drawing from the tile, and a road from the floor.
   */
  private fit(): void {
    this.baseFov = this.seat === 'flat' ? FLAT_FOV : fieldOfView(this.camera.aspect);
    this.camera.fov = this.baseFov;
    this.camera.near = this.seat === 'flat' ? Math.max(NEAR, this.distance * FLAT_NEAR) : NEAR;
    // The picture's middle moves down to the middle of what is not covered.
    if (this.seat === 'flat' && this.above !== this.below) {
      // The full size keeps the picture's shape: three takes its aspect from it.
      const { aspect } = this.camera;
      this.camera.setViewOffset(aspect, 1, 0, (this.below - this.above) / 2, aspect, 1);
    } else {
      this.camera.clearViewOffset();
    }
    this.camera.updateProjectionMatrix();
  }

  /** Where the camera sits. */
  get perspective(): Perspective {
    return this.seat;
  }

  /**
   * Moves the camera to another seat, level.
   *
   * @param seat The seat.
   */
  sit(seat: Perspective): void {
    if (seat === this.seat) {
      return;
    }
    const flat = this.seat === 'flat';
    this.seat = seat;
    if (flat) {
      this.yaw = 0;
      this.wantYaw = 0;
      this.fit();
    }
    this.wantPitch = seat === 'third' ? 0.3 : seat === 'shoulder' ? 0.1 : 0.05;
    this.pitch = this.wantPitch;
    this.cut = true;
  }

  /** How far in front of the camera the player's own body ends, where an aim from it starts. */
  get reach(): number {
    return this.seat === 'first' ? 0.3 : this.arm + 0.4;
  }

  /**
   * Narrows the view.
   *
   * @param zoom How far it looks in; 1 is unzoomed.
   */
  zoom(zoom: number): void {
    const fov = (2 * Math.atan(Math.tan((this.baseFov * Math.PI) / 360) / Math.max(1, zoom)) * 180) / Math.PI;
    if (Math.abs(fov - this.camera.fov) > 0.01) {
      this.camera.fov = fov;
      this.camera.updateProjectionMatrix();
    }
  }

  /**
   * Turns at once to look at a point, as a playtest's aim does.
   *
   * @param x The point's x.
   * @param y The point's y.
   * @param z The point's z.
   */
  lookAt(x: number, y: number, z: number): void {
    const from = this.camera.position;
    const dx = x - from.x;
    const dz = z - from.z;
    this.wantYaw += wrapAngle(Math.atan2(dx, dz) - this.wantYaw);
    this.wantPitch = Math.min(EYES_PITCH, Math.max(-EYES_PITCH, Math.atan2(from.y - y, Math.hypot(dx, dz))));
    this.yaw = this.wantYaw;
    this.pitch = this.wantPitch;
  }

  /**
   * Turns the camera.
   *
   * @param yaw Radians to turn about the character; positive turns the view to the left.
   * @param pitch Radians to tilt; positive looks further down.
   */
  turn(yaw: number, pitch: number): void {
    if (this.seat === 'flat') {
      return;
    }
    this.wantYaw += yaw;
    const [low, high] = this.seat === 'first' ? [-EYES_PITCH, EYES_PITCH] : this.seat === 'shoulder' ? [-0.9, 1.15] : [PITCH_MIN, PITCH_MAX];
    this.wantPitch = Math.min(high, Math.max(low, this.wantPitch + pitch));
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
    this.follow(dt, x, y, z, tuning, world);
    const held = this.held;
    if (held !== null) {
      // Seen flat it pans there instead, so the board never tips.
      // For a moment only the picture turns; to stay, the player's view does, from where it now stands.
      if (this.seat !== 'flat' && held.left > 0) {
        this.camera.lookAt(held.x, held.y, held.z);
      } else if (this.seat !== 'flat') {
        this.lookAt(held.x, held.y, held.z);
      }
      held.left -= dt;
      if (held.left <= 0) {
        this.held = null;
      }
    }
    const shaking = this.shaking;
    if (shaking.left > 0) {
      const size = (shaking.strength * shaking.left) / shaking.seconds;
      shaking.left -= dt;
      this.camera.position.x += (Math.random() - 0.5) * 2 * size;
      this.camera.position.y += (Math.random() - 0.5) * 2 * size;
      this.camera.position.z += (Math.random() - 0.5) * size;
    }
  }

  /**
   * Turns to look at a place: for some seconds and then back, or, with none, to stay — the player's
   * view turns there, and a flat view pans there.
   *
   * @param x The place's x.
   * @param y The place's y.
   * @param z The place's z.
   * @param seconds How long, or none to stay.
   */
  look(x: number, y: number, z: number, seconds?: number): void {
    // Turned at the next update, once it stands where the player now is.
    this.held = { x, y, z, left: seconds ?? (this.seat === 'flat' ? Infinity : 0) };
  }

  /**
   * Shakes the view, dying away.
   *
   * @param strength How far it is thrown, in meters.
   * @param seconds For how long.
   */
  shake(strength: number, seconds: number): void {
    this.shaking = { strength, left: seconds, seconds: Math.max(1e-3, seconds) };
  }

  /** Lets go of what it was held on, as a new round starts. */
  settle(): void {
    this.held = null;
    this.shaking.left = 0;
  }

  /** Places the camera for its seat. */
  private follow(dt: number, x: number, y: number, z: number, tuning: Tuning, world: World): void {
    if (this.seat === 'flat') {
      this.fromAfar(dt, x, y, z);
      return;
    }
    const scale = Math.min(4, Math.max(0.4, tuning.height / DEFAULTS.height));
    // A player falling off the floor is watched from above rather than followed down into the void.
    if (this.seat === 'first') {
      this.fromEyes(dt, x, Math.max(y, world.floorTop - 1.5) + tuning.height * EYES, z);
      return;
    }
    const over = this.seat === 'shoulder';
    const targetY = Math.max(y, world.floorTop - 1.5) + (tuning.cameraHeight + (over ? 0.25 : 0)) * scale;
    const distance = over ? SHOULDER_ARM * scale : tuning.cameraDistance * scale;
    if (over) {
      // To the character's right, which looking along +z is -x.
      x -= Math.cos(this.yaw) * SHOULDER_SIDE * scale;
      z += Math.sin(this.yaw) * SHOULDER_SIDE * scale;
    }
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
   * Looks at the framing's center, or the character's place, from the framing's angle and distance.
   *
   * @param dt Seconds since the last frame.
   * @param x The character's x.
   * @param y The height of its feet.
   * @param z The character's z.
   */
  private fromAfar(dt: number, x: number, y: number, z: number): void {
    const [tx, ty, tz] = this.held !== null
      ? [this.held.x, this.held.y, this.held.z]
      : this.framing.follows ? [x, Math.max(0, y) + this.framing.center[1], z] : this.framing.center;
    const ease = this.cut ? 1 : 1 - Math.exp(-dt * 8);
    this.lookX += (tx - this.lookX) * ease;
    this.lookY += (ty - this.lookY) * ease;
    this.lookZ += (tz - this.lookZ) * ease;
    this.cut = false;
    this.arm = this.distance;
    const flat = Math.cos(this.pitch) * this.arm;
    this.camera.position.set(this.lookX, this.lookY + Math.sin(this.pitch) * this.arm, this.lookZ + flat);
    this.camera.lookAt(this.lookX, this.lookY, this.lookZ);
  }

  /**
   * Stands the camera at the character's eyes, looking along the angles asked.
   *
   * @param dt Seconds since the last frame.
   * @param x The eyes' x.
   * @param y The eyes' height.
   * @param z The eyes' z.
   */
  private fromEyes(dt: number, x: number, y: number, z: number): void {
    const turn = this.cut ? 1 : 1 - Math.exp(-dt * 30);
    this.yaw += wrapAngle(this.wantYaw - this.yaw) * turn;
    this.pitch += (this.wantPitch - this.pitch) * turn;
    this.lookY = this.cut ? y : this.lookY + (y - this.lookY) * (1 - Math.exp(-dt * 18));
    this.cut = false;
    this.arm = 0;
    this.camera.position.set(x, this.lookY, z);
    const level = Math.cos(this.pitch);
    this.camera.lookAt(x + Math.sin(this.yaw) * level, this.lookY - Math.sin(this.pitch), z + Math.cos(this.yaw) * level);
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
   * @param above The share of its height covered at the top.
   * @param below The share covered at the bottom.
   */
  resize(aspect: number, above = 0, below = 0): void {
    this.camera.aspect = aspect;
    this.above = Math.min(0.3, Math.max(0, above));
    this.below = Math.min(0.3, Math.max(0, below));
    this.fit();
  }
}
