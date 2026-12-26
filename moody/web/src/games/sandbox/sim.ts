/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The game's simulation: the player's movement, advanced in fixed steps of {@link STEP}.
 *
 * The simulation is the authority on where the player is, and it is deterministic: it advances
 * only in whole steps, reads the world only through `world.ts`'s questions, and changes only through
 * named inputs ({@link Simulation.setMove}, {@link Simulation.pressJump}, {@link Simulation.releaseJump},
 * {@link Simulation.pressDash}, {@link Simulation.setTuning}, {@link Simulation.setWorld},
 * {@link Simulation.carry}, {@link Simulation.place}, {@link Simulation.launch}), so the same inputs
 * at the same steps give the same state. It imports nothing from three and touches no page, so it runs under Node;
 * drawing reads it and never writes to it.
 *
 * Movement is an arcade controller. The horizontal velocity chases the stick's target (walk speed
 * at a light push, run speed at a full one) with a capped change per step, `acceleration` while
 * pushing and `braking` when let go, both scaled by `airControl` in the air. A jump is buffered
 * for a moment before landing and allowed for a moment after leaving a ledge (coyote time), and
 * letting go of the button early cuts it short by falling faster while rising. A dash holds a
 * fixed velocity for `dashTime`, hovers in the air, and waits `dashCooldown` before the next.
 * Collisions are the height field's: the move is split into slices no longer than
 * {@link SLICE} and tried one axis at a time, so a wall stops the axis that hits it while the
 * other slides along, and a top no higher than {@link STEP_UP} is stepped onto. A floating column
 * (`world.ts`) is ground only for feet that reach its top from above, a wall only where it meets
 * the body between a step's height and the head, and a ceiling for a head rising into it, so a
 * world without one moves exactly as the height field alone.
 *
 * The world can change under a running game ({@link Simulation.setWorld}): the player keeps its
 * place, stands on whatever is now under it, is lifted onto a solid that appeared where it stands,
 * and falls where its ground went, by the same rule as walking off an edge. The lift goes only to
 * the top of what crosses the body, never to a platform hanging above it, and where the body does
 * not fit even there (a thin sign under a low ceiling) the player stays where it was.
 * @module
 */
import type { Tuning } from './tuning';
import { bodyBlocked, ceilingAbove, supportHeight, topAcross, type World } from './world';

/** The length of one simulation step in seconds (60 a second). */
export const STEP = 1 / 60;

/** How long a jump pressed before landing waits to fire, in seconds. */
const JUMP_BUFFER = 0.12;
/** How long after leaving the ground a jump is still allowed, in seconds. */
const COYOTE_TIME = 0.1;
/** How long a dash pressed during the cooldown waits to fire, in seconds. */
const DASH_BUFFER = 0.1;
/** How much faster the player falls while rising with the jump button let go, which makes a short hop. */
const JUMP_CUT_GRAVITY = 3;
/** The fastest fall, in meters per second, so a long drop stays readable. */
const MAX_FALL_SPEED = 30;
/** The tallest top the player steps onto without jumping; a taller one is a wall. */
const STEP_UP = 0.35;
/** How far down the player follows the ground while walking (down a ramp or a step) instead of falling. */
const SNAP_DOWN = 0.3;
/** The longest piece of a move tried at once, so a fast move cannot pass through a thin wall. */
const SLICE = 0.1;
/** How fast the player turns toward where it moves, in radians per second. */
const TURN_RATE = 14;
/** The ground speed above which the player turns toward its velocity. */
const TURN_SPEED = 0.2;

/**
 * The radius of the player's footprint for a character of a height, so a tall character keeps
 * its distance from walls and a small one fits through gaps.
 *
 * @param height The character's height in meters.
 * @returns The half width of its square footprint in meters.
 */
export function footprintRadius(height: number): number {
  return Math.min(0.6, Math.max(0.12, height * 0.17));
}

/** The player's movement: where it is, how it moves, and what happened to it, advanced one step at a time. */
export class Simulation {
  /** Where the player's feet are, in meters. */
  x = 0;
  y = 0;
  z = 0;
  /** Where they were one step ago, which drawing interpolates from. */
  prevX = 0;
  prevY = 0;
  prevZ = 0;
  /** The player's velocity in meters per second. */
  vx = 0;
  vy = 0;
  vz = 0;
  /** Where the player faces, in radians about y: 0 faces +z, a quarter turn faces +x. */
  yaw = 0;
  /** {@link Simulation.yaw} one step ago. */
  prevYaw = 0;
  /** Whether the player stands on something. */
  grounded = true;
  /** How many jumps, landings, and falls back to the spawn have happened, which drawing watches for changes. */
  jumps = 0;
  landings = 0;
  respawns = 0;
  /** How fast the player was falling when it last landed, in meters per second. */
  landingSpeed = 0;
  /** The upward speed the last jump started with, in meters per second. */
  launchSpeed = 0;
  /** The world the player moves in. */
  private world: World;
  /** The knobs the movement reads. */
  private tuning: Tuning;
  /** The footprint's half width, from the `height` knob. */
  private radius: number;
  /**
   * The half width a changed `height` asks for, taken up only once it fits where the player
   * stands, so that growing beside a wall never puts the player inside it (or on top of it).
   */
  private wantRadius: number;
  /** Where the stick points in world space (x and z), its length from 0 to 1. */
  private moveX = 0;
  private moveZ = 0;
  /** Seconds left for a pressed jump to fire. */
  private jumpBuffer = 0;
  /** Whether the jump button is held, which keeps a jump at its full height. */
  private jumpHeld = false;
  /** Seconds left in which leaving the ground still allows a jump. */
  private coyote = 0;
  /** Seconds left for a pressed dash to fire. */
  private dashBuffer = 0;
  /** Seconds left of the dash under way. */
  private dashTimer = 0;
  /** Seconds left before a dash may start. */
  private dashWait = 0;
  /** The direction of the dash under way. */
  private dashX = 0;
  private dashZ = 1;

  /**
   * Starts the player at the world's spawn.
   *
   * @param world The world to move in.
   * @param tuning The knobs to move by.
   */
  constructor(world: World, tuning: Tuning) {
    this.world = world;
    this.tuning = tuning;
    this.radius = footprintRadius(tuning.height);
    this.wantRadius = this.radius;
    this.placeAtSpawn();
  }

  /** Whether a dash is under way. */
  get dashing(): boolean {
    return this.dashTimer > 0;
  }

  /** The player's ground speed in meters per second. */
  get speed(): number {
    return Math.hypot(this.vx, this.vz);
  }

  /**
   * Changes the knobs the movement reads from the next step on.
   *
   * @param tuning The knobs.
   */
  setTuning(tuning: Tuning): void {
    this.tuning = tuning;
    this.wantRadius = footprintRadius(tuning.height);
  }

  /**
   * Changes the world the player moves in from the next step on, keeping the player's place.
   *
   * A player that the new world puts inside a solid is lifted onto the highest top that crosses
   * its body ({@link topAcross}), and left where it was where the body does not fit there either;
   * one whose ground went is left where it is and falls at the next step.
   *
   * @param world The world.
   */
  setWorld(world: World): void {
    this.world = world;
    this.liftOut();
  }

  /**
   * Lifts a player the world put inside a solid onto the highest top that crosses its body, and
   * leaves it where it is where it fits already or would not fit there either.
   */
  private liftOut(): void {
    if (!this.blocked(this.x, this.z)) {
      return;
    }
    const feet = this.y;
    const top = topAcross(this.world, this.x, this.z, this.radius, feet, feet + this.tuning.height);
    if (top <= feet) {
      return;
    }
    this.y = top;
    if (this.blocked(this.x, this.z)) {
      this.y = feet;
      return;
    }
    this.prevY = this.y;
    this.vy = 0;
    this.grounded = true;
  }

  /**
   * Moves the player with what it stands on, by a distance the thing moved since the last frame,
   * keeping where drawing interpolates from in step so the ride is smooth.
   *
   * @param dx The move along x.
   * @param dy The move along y.
   * @param dz The move along z.
   */
  carry(dx: number, dy: number, dz: number): void {
    this.x += dx;
    this.y += dy;
    this.z += dz;
    this.prevX += dx;
    this.prevY += dy;
    this.prevZ += dz;
  }

  /**
   * Puts the player at a place, standing still, as a script's teleport does.
   *
   * @param x The place's x.
   * @param y The height of the feet; the player falls from there to what is under it.
   * @param z The place's z.
   */
  place(x: number, y: number, z: number): void {
    this.x = x;
    this.y = y;
    this.z = z;
    this.prevX = x;
    this.prevY = y;
    this.prevZ = z;
    this.vx = 0;
    this.vy = 0;
    this.vz = 0;
    this.dashTimer = 0;
    this.grounded = false;
  }

  /** Puts the player back at the start, standing still, as a new round does. */
  restart(): void {
    this.placeAtSpawn();
    this.respawns += 1;
  }

  /**
   * Throws the player upward, as a script's jump pad does.
   *
   * @param speed The upward speed in meters per second.
   */
  launch(speed: number): void {
    this.vy = speed;
    this.launchSpeed = speed;
    this.grounded = false;
    this.coyote = 0;
    this.jumps += 1;
  }

  /**
   * Points the stick, in world space.
   *
   * @param x The x component.
   * @param z The z component; a vector longer than 1 is shortened to 1.
   */
  setMove(x: number, z: number): void {
    const length = Math.hypot(x, z);
    const scale = length > 1 ? 1 / length : 1;
    this.moveX = x * scale;
    this.moveZ = z * scale;
  }

  /** Presses the jump button: a jump fires at once where allowed, or as soon as it is within the buffer. */
  pressJump(): void {
    this.jumpBuffer = JUMP_BUFFER;
    this.jumpHeld = true;
  }

  /** Lets go of the jump button, which cuts a rising jump short. */
  releaseJump(): void {
    this.jumpHeld = false;
  }

  /** Presses the dash button: a dash starts at the next step its cooldown allows, within a short buffer. */
  pressDash(): void {
    this.dashBuffer = DASH_BUFFER;
  }

  /** Advances the simulation by one {@link STEP}. */
  step(): void {
    const t = this.tuning;
    this.prevX = this.x;
    this.prevY = this.y;
    this.prevZ = this.z;
    this.prevYaw = this.yaw;
    this.jumpBuffer -= STEP;
    this.dashBuffer -= STEP;
    this.dashWait -= STEP;
    this.coyote = this.grounded ? COYOTE_TIME : this.coyote - STEP;
    if (this.wantRadius !== this.radius && this.fits(this.x, this.z, this.wantRadius)) {
      this.radius = this.wantRadius;
    }

    this.startDash(t);
    if (this.dashTimer > 0) {
      this.vx = this.dashX * t.dashSpeed;
      this.vz = this.dashZ * t.dashSpeed;
      this.dashTimer -= STEP;
      if (this.dashTimer <= 0) {
        this.limitSpeed(Math.max(t.runSpeed, t.walkSpeed));
      }
    } else {
      this.steer(t);
    }

    if (this.jumpBuffer > 0 && this.coyote > 0) {
      this.launchSpeed = Math.sqrt(2 * t.gravity * t.jumpHeight);
      this.vy = this.launchSpeed;
      this.grounded = false;
      this.coyote = 0;
      this.jumpBuffer = 0;
      this.jumps += 1;
    }
    this.slide(this.vx * STEP, this.vz * STEP);
    this.settle(t);
    this.turn();
    if (this.y < this.world.killHeight) {
      this.respawns += 1;
      this.placeAtSpawn();
    }
  }

  /**
   * Puts the player back at the spawn, standing still and facing +z: on what stands under it, never
   * on a platform hanging over it, and lifted out of one that crosses its body.
   */
  private placeAtSpawn(): void {
    const [x, z] = this.world.spawn;
    this.x = x;
    this.z = z;
    this.y = Math.max(0, supportHeight(this.world, x, z, this.radius, -Infinity));
    this.prevX = this.x;
    this.prevY = this.y;
    this.prevZ = this.z;
    this.vx = 0;
    this.vy = 0;
    this.vz = 0;
    this.yaw = 0;
    this.prevYaw = 0;
    this.grounded = true;
    this.dashTimer = 0;
    this.liftOut();
  }

  /**
   * Starts a pressed dash once the cooldown allows it, toward the stick or, with the stick at rest, the facing.
   *
   * @param t The knobs.
   */
  private startDash(t: Tuning): void {
    if (this.dashBuffer <= 0 || this.dashWait > 0 || this.dashTimer > 0) {
      return;
    }
    const length = Math.hypot(this.moveX, this.moveZ);
    if (length > 0.1) {
      this.dashX = this.moveX / length;
      this.dashZ = this.moveZ / length;
    } else {
      this.dashX = Math.sin(this.yaw);
      this.dashZ = Math.cos(this.yaw);
    }
    this.dashTimer = t.dashTime;
    this.dashWait = t.dashTime + t.dashCooldown;
    this.dashBuffer = 0;
  }

  /**
   * Moves the horizontal velocity toward the stick's target by at most one step's worth of acceleration or braking.
   *
   * @param t The knobs.
   */
  private steer(t: Tuning): void {
    const push = Math.hypot(this.moveX, this.moveZ);
    const speed = targetSpeed(push, t.walkSpeed, t.runSpeed);
    const targetX = push > 0 ? (this.moveX / push) * speed : 0;
    const targetZ = push > 0 ? (this.moveZ / push) * speed : 0;
    const rate = (speed > 0 ? t.acceleration : t.braking) * (this.grounded ? 1 : t.airControl);
    const dx = targetX - this.vx;
    const dz = targetZ - this.vz;
    const change = Math.hypot(dx, dz);
    const most = rate * STEP;
    const scale = change > most ? most / change : 1;
    this.vx += dx * scale;
    this.vz += dz * scale;
  }

  /**
   * Shortens the horizontal velocity to a speed, keeping its direction.
   *
   * @param most The speed not to exceed.
   */
  private limitSpeed(most: number): void {
    const speed = Math.hypot(this.vx, this.vz);
    if (speed > most) {
      this.vx *= most / speed;
      this.vz *= most / speed;
    }
  }

  /**
   * Whether the footprint at a point would be inside a wall: a top too high to step onto from where the feet are.
   *
   * @param x The point's x.
   * @param z The point's z.
   * @returns `true` where the player cannot go.
   */
  private blocked(x: number, z: number): boolean {
    return !this.fits(x, z, this.radius);
  }

  /**
   * Whether a footprint at a point is clear of walls: no standing top too high to step onto from
   * where the feet are, and no floating column across the body.
   *
   * @param x The point's x.
   * @param z The point's z.
   * @param r The footprint's half width.
   * @returns `true` where the player fits.
   */
  private fits(x: number, z: number, r: number): boolean {
    const low = this.y + STEP_UP;
    return supportHeight(this.world, x, z, r, low) <= low && !bodyBlocked(this.world, x, z, r, low, this.y + this.tuning.height);
  }

  /**
   * Moves the player horizontally in slices, one axis at a time, stopping the axis a wall blocks.
   *
   * @param dx The move along x in meters.
   * @param dz The move along z in meters.
   */
  private slide(dx: number, dz: number): void {
    const slices = Math.max(1, Math.ceil(Math.max(Math.abs(dx), Math.abs(dz)) / SLICE));
    const sx = dx / slices;
    const sz = dz / slices;
    let moveX = true;
    let moveZ = true;
    for (let i = 0; i < slices; i += 1) {
      if (moveX) {
        if (this.blocked(this.x + sx, this.z)) {
          moveX = false;
          this.vx = 0;
        } else {
          this.x += sx;
        }
      }
      if (moveZ) {
        if (this.blocked(this.x, this.z + sz)) {
          moveZ = false;
          this.vz = 0;
        } else {
          this.z += sz;
        }
      }
      if (this.grounded) {
        this.followGround();
      }
    }
  }

  /** Keeps a walking player on the ground under it: up a step or a slope, or down one within {@link SNAP_DOWN}; else it starts to fall. */
  private followGround(): void {
    const ground = supportHeight(this.world, this.x, this.z, this.radius, this.y + STEP_UP);
    if (ground > this.y + STEP_UP) {
      return;
    }
    if (ground >= this.y - SNAP_DOWN) {
      this.y = ground;
    } else {
      this.grounded = false;
      this.vy = 0;
    }
  }

  /**
   * Moves an airborne player vertically under gravity and lands it on what it meets.
   *
   * The position advances by the step's mean velocity, which is exact under constant gravity, so
   * a full jump peaks at `jumpHeight` rather than a step's worth short of it.
   *
   * @param t The knobs.
   */
  private settle(t: Tuning): void {
    if (this.grounded) {
      this.vy = 0;
      return;
    }
    const before = this.vy;
    const from = this.y;
    if (this.dashTimer > 0) {
      this.vy = 0;
    } else {
      const gravity = this.vy > 0 && !this.jumpHeld ? t.gravity * JUMP_CUT_GRAVITY : t.gravity;
      this.vy = Math.max(-MAX_FALL_SPEED, this.vy - gravity * STEP);
    }
    this.y += ((before + this.vy) / 2) * STEP;
    if (this.y > from) {
      const head = t.height;
      const ceiling = ceilingAbove(this.world, this.x, this.z, this.radius, from + head, this.y + head);
      if (ceiling !== Infinity) {
        this.y = ceiling - head;
        this.vy = Math.min(0, this.vy);
      }
    }
    const ground = supportHeight(this.world, this.x, this.z, this.radius, from + STEP_UP);
    if (this.y <= ground) {
      this.y = ground;
      if (this.vy <= 0) {
        this.landingSpeed = -this.vy;
        this.vy = 0;
        this.grounded = true;
        this.landings += 1;
      }
    }
  }

  /** Turns the player toward where it moves, by at most {@link TURN_RATE} a second. */
  private turn(): void {
    if (Math.hypot(this.vx, this.vz) < TURN_SPEED) {
      return;
    }
    const target = Math.atan2(this.vx, this.vz);
    const delta = wrapAngle(target - this.yaw);
    const most = TURN_RATE * STEP;
    this.yaw = wrapAngle(this.yaw + Math.max(-most, Math.min(most, delta)));
    // Keep the previous yaw on the same side of the wrap, so drawing interpolates the short way.
    this.prevYaw = this.yaw - wrapAngle(this.yaw - this.prevYaw);
  }
}

/**
 * Brings an angle into `[-π, π]`.
 *
 * @param angle The angle in radians.
 * @returns The same direction, wrapped.
 */
export function wrapAngle(angle: number): number {
  return angle - Math.round(angle / (2 * Math.PI)) * 2 * Math.PI;
}

/**
 * The ground speed a push of the stick asks for: up to walk speed over the first half of its
 * travel, then up to run speed, reached a little before the stick's edge so a full push is easy
 * to hold.
 *
 * @param push How far the stick is pushed, from 0 to 1.
 * @param walk The walk speed.
 * @param run The run speed.
 * @returns The speed in meters per second.
 */
export function targetSpeed(push: number, walk: number, run: number): number {
  if (push <= 0) {
    return 0;
  }
  if (push <= 0.5) {
    return walk * (push / 0.5);
  }
  const t = Math.min(1, (push - 0.5) / 0.4);
  return walk + (Math.max(run, walk) - walk) * t;
}
