/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The short-lived things an action leaves: bursts of particles (blood, sparks, dust, splinters,
 * water, paint: whatever color is asked), marks left on the ground and on walls, and the streaks of
 * shots.
 *
 * Each is one instanced mesh of a fixed number of places (`world.limits`), used round and round, so
 * however long the shooting goes on it costs three draw calls and no memory: the oldest particle
 * and the oldest mark make way for the newest. A particle flies, falls, and where asked leaves a
 * mark where it lands.
 * @module
 */
import {
  CanvasTexture,
  Color,
  DynamicDrawUsage,
  InstancedMesh,
  Matrix4,
  MeshBasicMaterial,
  MeshLambertMaterial,
  PlaneGeometry,
  Quaternion,
  TetrahedronGeometry,
  Vector3,
  BoxGeometry,
  Sprite,
  SpriteMaterial,
  type Scene,
} from 'three';
import { LIMITS, seeded } from './things';

/** A particle in flight. */
interface Particle {
  alive: boolean;
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  size: number;
  left: number;
  /** Whether it leaves a mark where it lands. */
  stains: boolean;
  color: Color;
}

/** What a burst is made of. */
export interface Burst {
  color: string;
  /** How many particles. */
  count: number;
  /** How fast they fly off, in m/s. */
  speed?: number;
  /** Their size in meters. */
  size?: number;
  /** Which way most of them go. */
  along?: readonly [number, number, number];
  /** Whether those that land leave marks. */
  stains?: boolean;
}

/** A pool still spreading: its mark's slot and how wide it gets over how long. */
interface Pool {
  slot: number;
  width: number;
  seconds: number;
  age: number;
}

/** A cloud that swells and fades. */
interface Puff {
  sprite: Sprite;
  size: number;
  left: number;
}

/** How many clouds show at once, and how long each lasts, in seconds. */
const PUFFS = 6;
const PUFF_SECONDS = 0.45;

/** How fast particles fall, in m/s². */
const GRAVITY = 14;
/** How long a streak stays, in seconds. */
const STREAK_SECONDS = 0.07;

/**
 * Draws a splat: a blot with drops around it, white, to be tinted by each mark's color.
 *
 * @returns Its texture.
 */
function splat(): CanvasTexture {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext('2d');
  if (context !== null) {
    context.fillStyle = '#ffffff';
    const next = seeded('splat');
    const dot = (x: number, y: number, r: number): void => {
      context.beginPath();
      context.arc(x, y, r, 0, Math.PI * 2);
      context.fill();
    };
    dot(64, 64, 26);
    for (let i = 0; i < 14; i += 1) {
      const angle = next() * Math.PI * 2;
      const reach = 16 + next() * 20;
      dot(64 + Math.cos(angle) * reach, 64 + Math.sin(angle) * reach, 6 + next() * 10);
    }
    for (let i = 0; i < 16; i += 1) {
      const angle = next() * Math.PI * 2;
      const reach = 42 + next() * 18;
      dot(64 + Math.cos(angle) * reach, 64 + Math.sin(angle) * reach, 1.5 + next() * 3.5);
    }
  }
  return new CanvasTexture(canvas);
}

/** The particles, marks, and streaks in the scene. */
export class Effects {
  private readonly bits: InstancedMesh;
  private readonly stains: InstancedMesh;
  private readonly streaks: InstancedMesh;
  private readonly particles: Particle[] = [];
  /** Pools still spreading. */
  private readonly pools: Pool[] = [];
  /** The clouds a heavy hit throws, reused in turn. */
  private readonly puffs: Puff[] = [];
  private nextPuff = 0;
  /** How long each streak has left. */
  private readonly streakLeft: number[] = [];
  private nextParticle = 0;
  private nextMark = 0;
  private nextStreak = 0;
  private live = 0;
  private readonly matrix = new Matrix4();
  private readonly turn = new Quaternion();
  private readonly at = new Vector3();
  private readonly scale = new Vector3();
  private readonly axis = new Vector3();
  private readonly tone = new Color();
  private readonly random = Math.random;

  /**
   * Adds the empty meshes to a scene.
   *
   * @param scene The scene.
   * @param lite Whether the screen is a phone's, which gets half the particles.
   */
  constructor(scene: Scene, lite: boolean) {
    const count = lite ? Math.floor(LIMITS.particles / 2) : LIMITS.particles;
    this.bits = new InstancedMesh(new TetrahedronGeometry(1), new MeshLambertMaterial({ flatShading: true }), count);
    const flat = new MeshBasicMaterial({
      map: splat(),
      transparent: true,
      opacity: 0.93,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -3,
      polygonOffsetUnits: -3,
    });
    this.stains = new InstancedMesh(new PlaneGeometry(1, 1), flat, LIMITS.marks);
    this.streaks = new InstancedMesh(new BoxGeometry(1, 1, 1), new MeshBasicMaterial({ transparent: true, opacity: 0.85 }), LIMITS.shots);
    for (const mesh of [this.bits, this.stains, this.streaks]) {
      mesh.instanceMatrix.setUsage(DynamicDrawUsage);
      mesh.frustumCulled = false;
      this.matrix.makeScale(0, 0, 0);
      for (let i = 0; i < mesh.count; i += 1) {
        mesh.setMatrixAt(i, this.matrix);
        mesh.setColorAt(i, this.tone.set('#ffffff'));
      }
      scene.add(mesh);
    }
    for (let i = 0; i < PUFFS; i += 1) {
      const sprite = new Sprite(new SpriteMaterial({ map: flat.map, transparent: true, depthWrite: false }));
      sprite.visible = false;
      scene.add(sprite);
      this.puffs.push({ sprite, size: 0, left: 0 });
    }
    for (let i = 0; i < count; i += 1) {
      this.particles.push({ alive: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, size: 0, left: 0, stains: false, color: new Color() });
    }
  }

  /**
   * Throws particles out from a place.
   *
   * @param at The place.
   * @param burst What they are made of.
   */
  burst(at: readonly [number, number, number], burst: Burst): void {
    const { color, speed = 4, size = 0.07, along = [0, 0.4, 0], stains = false } = burst;
    const count = Math.min(120, Math.max(0, Math.round(burst.count)));
    this.tone.set(color);
    for (let i = 0; i < count; i += 1) {
      const slot = this.nextParticle;
      this.nextParticle = (slot + 1) % this.particles.length;
      const particle = this.particles[slot];
      if (particle === undefined) {
        continue;
      }
      if (!particle.alive) {
        this.live += 1;
      }
      const push = speed * (0.35 + this.random() * 0.75);
      particle.alive = true;
      particle.x = at[0];
      particle.y = at[1];
      particle.z = at[2];
      particle.vx = (this.random() - 0.5) * speed + along[0] * push;
      particle.vy = (this.random() - 0.25) * speed * 0.8 + along[1] * push;
      particle.vz = (this.random() - 0.5) * speed + along[2] * push;
      particle.size = size * (0.5 + this.random());
      particle.left = 0.6 + this.random() * 0.9;
      particle.stains = stains && this.random() < 0.3;
      particle.color.copy(this.tone).multiplyScalar(0.8 + this.random() * 0.4);
      this.bits.setColorAt(slot, particle.color);
    }
    if (this.bits.instanceColor !== null) {
      this.bits.instanceColor.needsUpdate = true;
    }
  }

  /**
   * Leaves a mark flat on a surface.
   *
   * @param at Where.
   * @param normal The way the surface faces.
   * @param size Its width in meters.
   * @param color Its color.
   */
  mark(at: readonly [number, number, number], normal: readonly [number, number, number], size: number, color: string): number {
    const slot = this.nextMark;
    // A slot taken over is no longer the pool that was spreading in it.
    const spreading = this.pools.findIndex((pool) => pool.slot === slot);
    if (spreading >= 0) {
      this.pools.splice(spreading, 1);
    }
    this.nextMark = (slot + 1) % this.stains.count;
    this.axis.set(normal[0], normal[1], normal[2]).normalize();
    this.turn.setFromUnitVectors(this.scale.set(0, 0, 1), this.axis);
    const spin = new Quaternion().setFromAxisAngle(this.axis, this.random() * Math.PI * 2);
    this.turn.premultiply(spin);
    // Lifted a hair, and each by a little more than the last, so marks neither sink nor flicker.
    this.at.set(at[0], at[1], at[2]).addScaledVector(this.axis, 0.012 + (slot % 16) * 0.0004);
    this.matrix.compose(this.at, this.turn, this.scale.set(size, size, 1));
    this.stains.setMatrixAt(slot, this.matrix);
    this.stains.setColorAt(slot, this.tone.set(color));
    this.stains.instanceMatrix.needsUpdate = true;
    if (this.stains.instanceColor !== null) {
      this.stains.instanceColor.needsUpdate = true;
    }
    return slot;
  }

  /**
   * Leaves a pool on the ground that spreads to its width.
   *
   * @param at Where.
   * @param width Its width once spread, in meters.
   * @param color Its color.
   * @param seconds How long it spreads.
   */
  pool(at: readonly [number, number, number], width: number, color: string, seconds: number): void {
    const slot = this.mark(at, [0, 1, 0], width * 0.3, color);
    this.pools.push({ slot, width, seconds: Math.max(0.1, seconds), age: 0 });
  }

  /**
   * Throws a cloud that swells and fades, which shows from far where drops do not.
   *
   * @param at Where.
   * @param color Its color.
   * @param size Its width in meters at its widest.
   */
  puff(at: readonly [number, number, number], color: string, size: number): void {
    const puff = this.puffs[this.nextPuff];
    this.nextPuff = (this.nextPuff + 1) % PUFFS;
    if (puff === undefined) {
      return;
    }
    puff.sprite.position.set(at[0], at[1], at[2]);
    puff.sprite.material.color.set(color);
    puff.sprite.material.rotation = this.random() * Math.PI * 2;
    puff.sprite.scale.setScalar(size * 0.4);
    puff.sprite.visible = true;
    puff.size = size;
    puff.left = PUFF_SECONDS;
  }

  /** Swells the clouds and spreads the pools. */
  private spread(dt: number): void {
    for (const puff of this.puffs) {
      if (puff.left > 0) {
        puff.left -= dt;
        const gone = 1 - Math.max(0, puff.left) / PUFF_SECONDS;
        puff.sprite.scale.setScalar(puff.size * (0.4 + 0.6 * Math.sqrt(gone)));
        puff.sprite.material.opacity = 1 - gone * gone;
        puff.sprite.visible = puff.left > 0;
      }
    }
    for (let i = this.pools.length - 1; i >= 0; i -= 1) {
      const pool = this.pools[i];
      if (pool === undefined) {
        continue;
      }
      pool.age += dt;
      const done = Math.min(1, pool.age / pool.seconds);
      const width = pool.width * (0.3 + 0.7 * (1 - (1 - done) * (1 - done)));
      this.stains.getMatrixAt(pool.slot, this.matrix);
      this.matrix.decompose(this.at, this.turn, this.scale);
      this.stains.setMatrixAt(pool.slot, this.matrix.compose(this.at, this.turn, this.scale.set(width, width, 1)));
      this.stains.instanceMatrix.needsUpdate = true;
      if (done >= 1) {
        this.pools.splice(i, 1);
      }
    }
  }

  /**
   * Draws a shot's streak for an instant.
   *
   * @param from Where it starts.
   * @param to Where it ends.
   * @param color Its color.
   * @param thickness Its width in meters.
   */
  streak(from: Vector3, to: Vector3, color: string, thickness: number): void {
    const slot = this.nextStreak;
    this.nextStreak = (slot + 1) % this.streaks.count;
    const length = from.distanceTo(to);
    this.at.copy(from).add(to).multiplyScalar(0.5);
    this.axis.copy(to).sub(from).normalize();
    this.turn.setFromUnitVectors(this.scale.set(0, 0, 1), this.axis);
    this.matrix.compose(this.at, this.turn, this.scale.set(thickness, thickness, length));
    this.streaks.setMatrixAt(slot, this.matrix);
    this.streaks.setColorAt(slot, this.tone.set(color));
    this.streakLeft[slot] = STREAK_SECONDS;
    this.streaks.instanceMatrix.needsUpdate = true;
    if (this.streaks.instanceColor !== null) {
      this.streaks.instanceColor.needsUpdate = true;
    }
  }

  /**
   * Advances the particles and fades the streaks.
   *
   * @param dt Seconds since the last frame.
   * @param floor The height of the ground under a point.
   */
  update(dt: number, floor: (x: number, z: number, below: number) => number): void {
    this.spread(dt);
    for (let i = 0; i < this.streakLeft.length; i += 1) {
      const left = this.streakLeft[i] ?? 0;
      if (left > 0) {
        this.streakLeft[i] = left - dt;
        if (left - dt <= 0) {
          this.matrix.makeScale(0, 0, 0);
          this.streaks.setMatrixAt(i, this.matrix);
          this.streaks.instanceMatrix.needsUpdate = true;
        }
      }
    }
    if (this.live === 0) {
      return;
    }
    for (let i = 0; i < this.particles.length; i += 1) {
      const particle = this.particles[i];
      if (!particle?.alive) {
        continue;
      }
      particle.left -= dt;
      particle.vy -= GRAVITY * dt;
      particle.x += particle.vx * dt;
      particle.z += particle.vz * dt;
      const before = particle.y;
      particle.y += particle.vy * dt;
      const ground = floor(particle.x, particle.z, before + 0.05);
      const landed = particle.y <= ground;
      if (landed || particle.left <= 0) {
        particle.alive = false;
        this.live -= 1;
        if (landed && particle.stains) {
          this.mark([particle.x, ground, particle.z], [0, 1, 0], particle.size * 6, `#${particle.color.getHexString()}`);
        }
        this.matrix.makeScale(0, 0, 0);
      } else {
        this.turn.setFromAxisAngle(this.axis.set(1, 0.3, 0.2).normalize(), particle.left * 9);
        this.matrix.compose(this.at.set(particle.x, particle.y, particle.z), this.turn, this.scale.setScalar(particle.size));
      }
      this.bits.setMatrixAt(i, this.matrix);
    }
    this.bits.instanceMatrix.needsUpdate = true;
  }

  /** Takes every particle, mark, and streak away. */
  clear(): void {
    this.matrix.makeScale(0, 0, 0);
    for (const mesh of [this.bits, this.stains, this.streaks]) {
      for (let i = 0; i < mesh.count; i += 1) {
        mesh.setMatrixAt(i, this.matrix);
      }
      mesh.instanceMatrix.needsUpdate = true;
    }
    for (const particle of this.particles) {
      particle.alive = false;
    }
    this.streakLeft.length = 0;
    this.live = 0;
    this.pools.length = 0;
    for (const puff of this.puffs) {
      puff.left = 0;
      puff.sprite.visible = false;
    }
  }
}
