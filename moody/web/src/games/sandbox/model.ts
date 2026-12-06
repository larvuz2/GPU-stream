/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The model tiers: a character's `.glb` played by its own clips (`rigged`), or moved as a whole
 * where it has no skeleton or no clips (`toy`).
 *
 * Every model is normalized as it loads, since a generated file comes at whatever size and place
 * its service chose: scaled to one unit tall (the loop scales it to the `height` knob), its feet
 * set on the ground and its middle on the origin, measured from its skinned rest pose, then turned
 * by `character.facing` plus the `facing` knob so that it faces +z like every figure. Its textures
 * are brought down to {@link MAX_TEXTURE} pixels a side, which is all a character on screen shows,
 * and on a phone its normal map is dropped, which saves both memory and shading on the screens
 * least able to spare them.
 *
 * A rigged model plays its clips by name, matched loosely (`idle`, `walk`, `run`, `jump`, and the
 * usual other words for each), blended by weights that ease toward the clip the motion asks for.
 * The simulation owns the character's place, so each clip is made to stay where it is: the
 * drift of a root bone's translation across a clip (root motion) is taken out, and the jump
 * clip's lift is clamped to the root's rest height, since the simulation is what lifts the
 * character. Walk and run play at the rate that keeps a planted foot still on the ground: the
 * speed of the foot while it touches the floor is measured from the clip itself (sampling the
 * lowest bones through the cycle), and the clip's rate is the ground speed over that. The jump
 * clip is not played in time but posed by the jump: the clip's own takeoff, apex, and landing are
 * found from its root's lift, and the simulation's vertical speed picks the matching moment, so a
 * short hop, a full jump, and a fall off a ledge each show the right part of it. A missing clip
 * falls back to its neighbor (walk for run, run for walk, idle for both, the rest pose for idle).
 * A skinned model none of whose clips plays a role is a `toy`, so `rigged` always plays its clips.
 * @module
 */
import {
  AnimationMixer,
  Bone,
  Box3,
  Group,
  MeshStandardMaterial,
  Quaternion,
  SkinnedMesh,
  type Texture,
  Vector3,
  VectorKeyframeTrack,
  type AnimationAction,
  type AnimationClip,
  type Object3D,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { CharacterTier } from '../bridge';
import { disposeTree, isMesh, Squash, type Figure, type Motion } from './figure';

/** The longest side a model's texture is kept at, in pixels. */
const MAX_TEXTURE = 1024;
/** How many poses per cycle a clip is sampled at to find its feet's speed. */
const FOOT_SAMPLES = 48;
/** The ground speed below which the character stands, and above which it walks again (hysteresis). */
const IDLE_BELOW = 0.15;
const MOVE_ABOVE = 0.35;

/** The words a clip's name is matched by, for each role, best first. */
const ROLES = {
  idle: ['idle', 'stand', 'breath', 'rest', 'wait'],
  walk: ['walk'],
  run: ['run', 'jog', 'sprint'],
  jump: ['jump', 'leap', 'hop', 'air', 'fall'],
} as const;

/** A role a clip can play. */
type Role = keyof typeof ROLES;

/**
 * Brings a texture down to {@link MAX_TEXTURE} pixels a side, redrawing its image on a canvas.
 *
 * @param texture The texture.
 */
function shrink(texture: Texture): void {
  const image: unknown = texture.image;
  if (!(image instanceof ImageBitmap || image instanceof HTMLImageElement || image instanceof HTMLCanvasElement)) {
    return;
  }
  const side = Math.max(image.width, image.height);
  if (side <= MAX_TEXTURE) {
    return;
  }
  const fit = MAX_TEXTURE / side;
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(image.width * fit));
  canvas.height = Math.max(1, Math.round(image.height * fit));
  canvas.getContext('2d')?.drawImage(image, 0, 0, canvas.width, canvas.height);
  if (image instanceof ImageBitmap) {
    image.close();
  }
  texture.image = canvas;
  texture.needsUpdate = true;
}

/**
 * Prepares a model's meshes for the playground: textures shrunk, the normal map dropped on a
 * phone, no cast shadows (the character has its blob), and skinned meshes never culled, since
 * their bounds are their rest pose's. A prop placed in the world (`props.ts`) turns cast
 * shadows back on afterward, since it has no blob.
 *
 * @param root The model.
 * @param lite Whether the screen is a phone's.
 * @param anisotropy The textures' anisotropic filtering.
 */
export function prepareMeshes(root: Object3D, lite: boolean, anisotropy: number): void {
  root.traverse((node) => {
    if (!isMesh(node)) {
      return;
    }
    node.castShadow = false;
    node.receiveShadow = false;
    if (node instanceof SkinnedMesh) {
      node.frustumCulled = false;
    }
    const materials: unknown[] = Array.isArray(node.material) ? node.material : [node.material];
    for (const material of materials) {
      if (!(material instanceof MeshStandardMaterial)) {
        continue;
      }
      if (lite && material.normalMap !== null) {
        material.normalMap.dispose();
        material.normalMap = null;
        material.needsUpdate = true;
      }
      for (const texture of [material.map, material.normalMap, material.roughnessMap, material.metalnessMap, material.emissiveMap]) {
        if (texture !== null) {
          shrink(texture);
          texture.anisotropy = anisotropy;
        }
      }
    }
  });
}

/**
 * Finds the clip that plays a role, by name: an exact match first, then a name containing one of
 * the role's words.
 *
 * @param clips The model's clips.
 * @param role The role.
 * @param taken Clips already given a role, which are not given another.
 * @returns The clip, or `null` where none matches.
 */
function findClip(clips: readonly AnimationClip[], role: Role, taken: ReadonlySet<AnimationClip>): AnimationClip | null {
  for (const word of ROLES[role]) {
    const exact = clips.find((clip) => !taken.has(clip) && clip.name.toLowerCase() === word);
    if (exact !== undefined) {
      return exact;
    }
  }
  for (const word of ROLES[role]) {
    const loose = clips.find((clip) => !taken.has(clip) && clip.name.toLowerCase().includes(word));
    if (loose !== undefined) {
      return loose;
    }
  }
  return null;
}

/** Where a jump clip leaves the ground, peaks, and comes down, in seconds into the clip; takeoff may be negative, wrapping from its end. */
interface JumpTiming {
  takeoff: number;
  peak: number;
  land: number;
}

/**
 * Whether an object is a bone.
 *
 * @param value The object.
 * @returns `true` for a {@link Bone}.
 */
function isBone(value: unknown): value is Bone {
  return value instanceof Bone;
}

/**
 * Finds a root bone's up axis in its parent's space.
 *
 * @param bone The root bone.
 * @returns The axis index (0, 1, or 2) and the sign that points up.
 */
function upAxis(bone: Object3D): [number, number] {
  const turn = new Quaternion();
  if (bone.parent !== null) {
    bone.parent.getWorldQuaternion(turn);
  }
  const up = new Vector3(0, 1, 0).applyQuaternion(turn.invert());
  const components = [up.x, up.y, up.z];
  let axis = 0;
  for (let i = 1; i < 3; i += 1) {
    if (Math.abs(components[i] ?? 0) > Math.abs(components[axis] ?? 0)) {
      axis = i;
    }
  }
  return [axis, Math.sign(components[axis] ?? 1) || 1];
}

/**
 * Keeps a clip in place: takes the drift out of each root bone's translation across the clip
 * and, for the jump, clamps its lift to the bone's rest height.
 *
 * @param clip The clip, changed in place.
 * @param root The model, where the clip's bones are found.
 * @param jump Whether this is the jump clip.
 * @returns For the jump clip, where its own jump takes off, peaks, and lands, found from the lift before it is clamped; else `null`.
 */
function keepInPlace(clip: AnimationClip, root: Object3D, jump: boolean): JumpTiming | null {
  let timing: JumpTiming | null = null;
  for (const track of clip.tracks) {
    if (!(track instanceof VectorKeyframeTrack) || !track.name.endsWith('.position')) {
      continue;
    }
    const target = track.name.slice(0, -'.position'.length);
    const bone = root.getObjectByName(target) ?? root.getObjectByProperty('uuid', target);
    if (!(bone instanceof Bone) || bone.parent instanceof Bone) {
      continue;
    }
    const [up, sign] = upAxis(bone);
    const { times, values } = track;
    const count = times.length;
    const span = (times[count - 1] ?? 0) - (times[0] ?? 0);
    if (count < 2 || span <= 0) {
      continue;
    }
    for (let axis = 0; axis < 3; axis += 1) {
      if (axis === up) {
        continue;
      }
      const drift = (values[(count - 1) * 3 + axis] ?? 0) - (values[axis] ?? 0);
      for (let k = 0; k < count; k += 1) {
        values[k * 3 + axis] = (values[k * 3 + axis] ?? 0) - (drift * ((times[k] ?? 0) - (times[0] ?? 0))) / span;
      }
    }
    if (jump) {
      const rest = bone.position.getComponent(up);
      const lift: number[] = [];
      for (let k = 0; k < count; k += 1) {
        const value = values[k * 3 + up] ?? rest;
        lift.push((value - rest) * sign);
        if ((value - rest) * sign > 0) {
          values[k * 3 + up] = rest;
        }
      }
      timing = jumpTiming(times, lift, clip.duration);
    }
  }
  return timing;
}

/**
 * Finds a jump clip's takeoff, apex, and landing from its root's lift above rest.
 *
 * @param times The keys' times.
 * @param lift The root's lift at each key.
 * @param duration The clip's length.
 * @returns The timing, or `null` where the root never rises.
 */
function jumpTiming(times: ArrayLike<number>, lift: readonly number[], duration: number): JumpTiming | null {
  const count = lift.length;
  let peak = 0;
  for (let k = 1; k < count; k += 1) {
    if ((lift[k] ?? 0) > (lift[peak] ?? 0)) {
      peak = k;
    }
  }
  if ((lift[peak] ?? 0) <= 0) {
    return null;
  }
  const at = (k: number): number => times[((k % count) + count) % count] ?? 0;
  const liftAt = (k: number): number => lift[((k % count) + count) % count] ?? 0;
  const unwrap = (k: number): number => at(k) + Math.floor(k / count) * duration;
  let before = peak;
  while (before > peak - count && liftAt(before - 1) > 0) {
    before -= 1;
  }
  let after = peak;
  while (after < peak + count && liftAt(after + 1) > 0) {
    after += 1;
  }
  return { takeoff: unwrap(before - 1), peak: at(peak), land: unwrap(after + 1) };
}

/**
 * Measures how fast a clip's planted foot moves under the body, which is the ground speed at
 * which the clip plays without the feet sliding.
 *
 * @param mixer The model's mixer.
 * @param clip The clip.
 * @param feet The two lowest bones of the rest pose.
 * @param root The figure, in whose space (one unit tall) the feet are measured.
 * @returns The speed in body heights a second, or `null` where the clip shows no planted foot.
 */
function footSpeed(mixer: AnimationMixer, clip: AnimationClip, feet: readonly Object3D[], root: Object3D): number | null {
  const action = mixer.clipAction(clip);
  action.reset().play();
  const tracks = feet.map((): Vector3[] => []);
  const step = clip.duration / FOOT_SAMPLES;
  for (let k = 0; k <= FOOT_SAMPLES; k += 1) {
    mixer.setTime(k * step);
    root.updateMatrixWorld(true);
    feet.forEach((foot, i) => {
      tracks[i]?.push(foot.getWorldPosition(new Vector3()));
    });
  }
  action.stop();
  const speeds: number[] = [];
  for (const track of tracks) {
    const lowest = Math.min(...track.map((point) => point.y));
    for (let k = 1; k < track.length; k += 1) {
      const a = track[k - 1];
      const b = track[k];
      if (a !== undefined && b !== undefined && a.y < lowest + 0.02 && b.y < lowest + 0.02) {
        speeds.push(Math.hypot(b.x - a.x, b.z - a.z) / step);
      }
    }
  }
  if (speeds.length < 3) {
    return null;
  }
  speeds.sort((a, b) => a - b);
  const median = speeds[speeds.length >> 1] ?? 0;
  return median > 0.05 && median < 8 ? median : null;
}

/**
 * The two lowest bones of the rest pose a little apart: the feet.
 *
 * @param bones The skeleton's bones.
 * @returns Up to two bones.
 */
function findFeet(bones: readonly Bone[]): Bone[] {
  const placed = bones.map((bone) => ({ bone, at: bone.getWorldPosition(new Vector3()) })).sort((a, b) => a.at.y - b.at.y);
  const first = placed[0];
  if (first === undefined) {
    return [];
  }
  const second = placed.find((entry) => Math.hypot(entry.at.x - first.at.x, entry.at.z - first.at.z) > 0.08);
  return second === undefined ? [first.bone] : [first.bone, second.bone];
}

/**
 * Wraps a model in the groups that normalize it: `fit` scales it to one unit tall with its feet
 * on the origin, `turn` faces it forward.
 *
 * @param model The model's scene.
 * @returns The figure's root and its turning group.
 * @throws An `Error` where the model has no size to measure.
 */
function normalize(model: Object3D): { object: Group; turn: Group } {
  model.updateMatrixWorld(true);
  const box = new Box3().setFromObject(model);
  const size = box.getSize(new Vector3());
  if (box.isEmpty() || !(size.y > 1e-6) || !Number.isFinite(size.y)) {
    throw new Error('The model has nothing to show.');
  }
  const center = box.getCenter(new Vector3());
  const scale = 1 / size.y;
  const fit = new Group();
  fit.scale.setScalar(scale);
  fit.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
  fit.add(model);
  const turn = new Group();
  turn.add(fit);
  const object = new Group();
  object.add(turn);
  object.updateMatrixWorld(true);
  return { object, turn };
}

/** A clip given a role, with the action that plays it and its eased weight. */
interface Played {
  role: Role;
  clip: AnimationClip;
  action: AnimationAction;
  weight: number;
}

/** A model played by its own skeleton and clips. */
class Rigged implements Figure {
  readonly tier: CharacterTier = 'rigged';
  readonly clips: readonly string[];
  readonly object: Group;
  private readonly turn: Group;
  private readonly mixer: AnimationMixer;
  /** The clips by role; a missing role is `null`. */
  private readonly idle: Played | null;
  private readonly walk: Played | null;
  private readonly run: Played | null;
  private readonly jump: Played | null;
  private readonly played: Played[];
  /** The speeds at which walk and run keep their feet planted, in body heights a second. */
  private readonly walkPace: number;
  private readonly runPace: number;
  private readonly timing: JumpTiming | null;
  /** What it was doing on the ground, for hysteresis. */
  private ground: Role = 'idle';
  /** Seconds left of the landing, during which the jump clip plays on as it fades out. */
  private landing = 0;

  /**
   * Sets up a rigged model.
   *
   * @param model The model's scene.
   * @param animations Its clips.
   */
  constructor(model: Object3D, animations: readonly AnimationClip[]) {
    const { object, turn } = normalize(model);
    this.object = object;
    this.turn = turn;
    this.mixer = new AnimationMixer(model);
    const taken = new Set<AnimationClip>();
    const pick = (role: Role): AnimationClip | null => {
      const clip = findClip(animations, role, taken);
      if (clip !== null) {
        taken.add(clip);
      }
      return clip;
    };
    const idleClip = pick('idle');
    const walkClip = pick('walk');
    const runClip = pick('run');
    const jumpClip = pick('jump');
    let timing: JumpTiming | null = null;
    for (const clip of [idleClip, walkClip, runClip]) {
      if (clip !== null) {
        keepInPlace(clip, model, false);
      }
    }
    if (jumpClip !== null) {
      timing = keepInPlace(jumpClip, model, true);
    }
    this.timing = timing;

    const bones: Bone[] = [];
    model.traverse((node) => {
      if (isBone(node)) {
        bones.push(node);
      }
    });
    const feet = findFeet(bones);
    this.walkPace = (walkClip === null ? null : footSpeed(this.mixer, walkClip, feet, object)) ?? 0.45;
    this.runPace = (runClip === null ? null : footSpeed(this.mixer, runClip, feet, object)) ?? 1.3;

    const play = (role: Role, clip: AnimationClip | null): Played | null => {
      if (clip === null) {
        return null;
      }
      const action = this.mixer.clipAction(clip);
      action.reset().play();
      action.setEffectiveWeight(0);
      return { role, clip, action, weight: 0 };
    };
    this.idle = play('idle', idleClip);
    this.walk = play('walk', walkClip);
    this.run = play('run', runClip);
    this.jump = play('jump', jumpClip);
    this.played = [this.idle, this.walk, this.run, this.jump].filter((one) => one !== null);
    this.clips = this.played.map((one) => one.clip.name);
    if (this.jump !== null) {
      this.jump.action.timeScale = 0;
    }
    if (this.idle !== null) {
      this.idle.weight = 1;
      this.idle.action.setEffectiveWeight(1);
    }
    this.mixer.update(0);
  }

  /**
   * Turns the model so that it faces forward.
   *
   * @param radians The turn about y.
   */
  face(radians: number): void {
    this.turn.rotation.y = radians;
  }

  /**
   * Picks the clip for the motion, eases the weights toward it, and sets each clip's rate.
   *
   * @param motion What the character is doing.
   */
  update(motion: Motion): void {
    const { dt, speed } = motion;
    const threshold = (motion.walkSpeed + motion.runSpeed) / 2;
    if (this.ground === 'idle') {
      if (speed > MOVE_ABOVE) {
        this.ground = speed > threshold ? 'run' : 'walk';
      }
    } else if (speed < IDLE_BELOW) {
      this.ground = 'idle';
    } else if (this.ground === 'walk' && speed > threshold + 0.3) {
      this.ground = 'run';
    } else if (this.ground === 'run' && speed < threshold - 0.3) {
      this.ground = 'walk';
    }
    if (motion.landed) {
      this.landing = 0.25;
    }
    this.landing = Math.max(0, this.landing - dt);

    let want: Played | null;
    if (!motion.grounded && this.jump !== null) {
      want = this.jump;
      this.jump.action.time = this.airTime(motion);
    } else if (this.ground === 'run') {
      want = this.run ?? this.walk ?? this.idle;
    } else if (this.ground === 'walk') {
      want = this.walk ?? this.run ?? this.idle;
    } else {
      want = this.idle;
    }
    if (this.jump !== null) {
      this.jump.action.timeScale = this.landing > 0 && motion.grounded ? 1 : 0;
    }
    const pace = motion.height;
    for (const one of this.played) {
      if (one.role === 'walk' || one.role === 'run') {
        const natural = (one.role === 'walk' ? this.walkPace : this.runPace) * pace;
        one.action.timeScale = Math.min(2.2, Math.max(0.4, speed / natural));
      }
      const fade = one === want && want.role === 'jump' ? 12 : 6;
      one.weight += ((one === want ? 1 : 0) - one.weight) * (1 - Math.exp(-dt * fade));
      one.action.setEffectiveWeight(one.weight);
    }
    this.mixer.update(dt);
  }

  /**
   * The moment of the jump clip that matches the jump: rising from takeoff to apex as the upward
   * speed runs out, then down toward the landing, held just before it on a long fall.
   *
   * @param motion What the character is doing.
   * @returns Seconds into the jump clip.
   */
  private airTime(motion: Motion): number {
    const duration = this.jump?.clip.duration ?? 1;
    const timing = this.timing ?? { takeoff: duration * 0.15, peak: duration * 0.4, land: duration * 0.7 };
    const launch = motion.launchSpeed > 0.5 ? motion.launchSpeed : 6;
    const progress = Math.min(0.95, Math.max(0, 0.5 - (0.5 * motion.vy) / launch));
    const time =
      progress < 0.5
        ? timing.takeoff + (timing.peak - timing.takeoff) * (progress / 0.5)
        : timing.peak + (timing.land - timing.peak) * ((progress - 0.5) / 0.5);
    return ((time % duration) + duration) % duration;
  }

  /** Stops the clips and frees the model. */
  dispose(): void {
    this.mixer.stopAllAction();
    disposeTree(this.object);
  }
}

/** A model with no usable skeleton or clips, moved as a whole: it bobs, leans, and squashes. */
class Toy implements Figure {
  readonly tier: CharacterTier = 'toy';
  readonly clips: readonly string[] = [];
  readonly object: Group;
  private readonly turn: Group;
  /** The part that bobs, leans, and squashes, from the feet. */
  private readonly body: Group;
  private phase = 0;
  private hop = 0;
  private lean = 0;
  private readonly squash = new Squash();

  /**
   * Sets up a model to move as a whole.
   *
   * @param model The model's scene.
   */
  constructor(model: Object3D) {
    const { object, turn } = normalize(model);
    this.object = object;
    this.turn = turn;
    this.body = new Group();
    this.object.remove(turn);
    this.body.add(turn);
    this.object.add(this.body);
  }

  /**
   * Turns the model so that it faces forward.
   *
   * @param radians The turn about y.
   */
  face(radians: number): void {
    this.turn.rotation.y = radians;
  }

  /**
   * Animates the model as a whole.
   *
   * @param motion What the character is doing.
   */
  update(motion: Motion): void {
    const { dt } = motion;
    if (motion.jumped) {
      this.squash.kick(2.6);
    }
    if (motion.landed) {
      this.squash.kick(-Math.min(5, 0.5 + motion.landingSpeed * 0.28));
    }
    this.squash.update(dt);
    this.squash.apply(this.body);
    const ease = 1 - Math.exp(-dt * 10);
    const run = Math.min(1, motion.speed / Math.max(0.5, motion.runSpeed));
    this.hop += ((motion.grounded ? Math.min(1, motion.speed / 1.2) : 0) - this.hop) * ease;
    this.lean += (run * 0.16 + (motion.dashing ? 0.2 : 0) - this.lean) * ease;
    this.phase += (motion.speed * dt * Math.PI) / (0.5 * motion.height);
    this.body.position.y = Math.abs(Math.sin(this.phase)) * 0.05 * this.hop;
    this.body.rotation.x = this.lean;
    this.body.rotation.z = Math.sin(this.phase) * 0.07 * this.hop;
  }

  /** Frees the model. */
  dispose(): void {
    disposeTree(this.object);
  }
}

/**
 * Whether any of a model's clips plays a role.
 *
 * @param clips The model's clips.
 * @returns `true` where one is found by its name.
 */
function hasRoleClip(clips: readonly AnimationClip[]): boolean {
  const none = new Set<AnimationClip>();
  const roles: readonly Role[] = ['idle', 'walk', 'run', 'jump'];
  return roles.some((role) => findClip(clips, role, none) !== null);
}

/**
 * Reads a `.glb` into the figure it can be: rigged where it has a skinned mesh and a clip that
 * plays a role, else a toy.
 *
 * @param bytes The file.
 * @param lite Whether the screen is a phone's.
 * @param anisotropy The textures' anisotropic filtering.
 * @returns The figure, not yet shown.
 * @throws An `Error` where the file is not a model three can read.
 */
export async function loadModel(bytes: ArrayBuffer, lite: boolean, anisotropy: number): Promise<Figure> {
  const gltf = await new GLTFLoader().parseAsync(bytes, '');
  const model = gltf.scene;
  prepareMeshes(model, lite, anisotropy);
  const skinned = model.getObjectsByProperty('isSkinnedMesh', true).length > 0;
  return skinned && hasRoleClip(gltf.animations) ? new Rigged(model, gltf.animations) : new Toy(model);
}
