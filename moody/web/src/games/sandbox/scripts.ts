/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The game's scripts: behavior the world's data cannot say (things to collect, a score, an enemy,
 * a goal, a moving platform, sound), written by the agent against a small API and run inside the
 * game's frame. `moody/skills/games/references/game-scripts.md` is that API as the agent reads it.
 *
 * The frame's content policy runs inline script and nothing else: no `eval`, no `new Function`,
 * no fetch. So a script runs as an inline script element, its code wrapped in a function that
 * hands itself to this module under a token ({@link SCRIPT_GATE}), and called at once with the
 * script's own `game` object ({@link ScriptHost.start}). The wrapper names the code with a
 * `sourceURL` of its token, so an error's stack says which script and which line threw, whether it
 * threw while loading, in a hook, or later in a callback the script handed the browser.
 *
 * Everything a script does goes through its `game` object, which records it: the things it adds,
 * its hooks and timers, its line on the screen, and its sounds. A script replaced by a new version
 * or removed from the manifest is stopped and all of that is taken away; a script whose code is
 * unchanged keeps running untouched. A script that throws, at load or in a hook, is stopped the
 * same way and named in `problems` with its message and line; the game and the other scripts go
 * on. A script that never returns cannot be stopped from inside the frame; the studio reloads the
 * frame when an `apply` is not answered (`host.ts`).
 *
 * Scripts run in the frame's own realm, beside this program: the sandboxed frame and its content
 * policy are the boundary, and nothing here pretends to be one. The `game` object is the API a
 * script is written against, not a wall around it.
 *
 * A game with an action also gives scripts what was fired, hit, and brought down
 * (`onFire`, `onHit`, `onKill`), what the crosshair covers, the ammo, bursts and marks of any
 * color, a banner, the game's own sounds, and a new round.
 *
 * Hooks run once a frame, after the controls are read and before the player moves, in manifest
 * order: each script's frame hooks, its timers, then the touch hooks for every thing the player
 * began to touch. Time is game time, which stands still while the game is paused.
 * @module
 */
import type { GameProblem, GameScript } from '../bridge';
import type { Vector } from './aim';
import type { Arms } from './action';
import type { OrbitCamera } from './camera';
import { sees, type Nav } from './nav';
import type { Effects } from './effects';
import type { Life } from './life';
import { Meter, type MeterKind } from './meter';
import { meet, type Hole, type Motions, type Angles, type Reach } from './motion';
import { courseOf, type Course, type Located, type Place } from './path';
import type { PointerAct, Spot, Way } from './pointer';
import type { Ending, Outcome, Screen } from './ui';
import { UNLOCK_EVENTS, type Sounds, type Effect } from './sounds';
import type { World } from './world';
import type { Entry, Props } from './props';
import { footprintRadius, type Simulation } from './sim';
import { changedFields, columnOf, FLOOR_TOP, isLit, LIMITS, readThing, SCRIPT_LIMITS, type Thing, nameOf } from './things';

/** The global name a running script's wrapper hands itself to, for the moment it runs. */
export const SCRIPT_GATE = '__moodyGameScript';
/** How a script's code is named in stacks: its token follows. */
const SOURCE_PREFIX = 'moody-script-';
/** What a problem says of a field a thing's shape has no use for. */
const DOES_NOT_APPLY = 'does not apply to a';

/** Whether a roll's place is `[x, z, radius]` rather than a thing. */
function isPlace(value: unknown): value is readonly [number, number, number] {
  return Array.isArray(value) && value.length === 3 && value.every((item) => typeof item === 'number' && Number.isFinite(item));
}

/** Whether `into` names one place rather than a list of them. */
function isTarget(value: RollTarget | readonly RollTarget[]): value is RollTarget {
  return isPlace(value) || !Array.isArray(value);
}

/** The lines the wrapper puts before a script's first line. */
const WRAPPER_LINES = 1;

/** A handle to a thing, as a script holds it. */
export interface ThingHandle {
  /** What it is called on screen: its `label`, else its species or kind. */
  readonly name: string;
  /** The thing's id. */
  readonly id: string;
  /** Where the middle of its bottom is, `[x, y, z]`; setting it moves the thing. */
  at: [number, number, number];
  /** Whether it shows; a hidden thing is not solid either. */
  visible: boolean;
  /** Whether it was taken out of the world. */
  readonly removed: boolean;
  /** The damage it can still take. */
  readonly health: number;
  /** Whether it was brought down. */
  readonly down: boolean;
  /** Takes health from it, as a hit does; a trap or a fire does this. */
  hurt(damage: number): void;
  /** One of its fields (`moody/game.json`, `world.thing`). */
  get(field: string): unknown;
  /** Changes some of its fields, checked as the world's are; a wrong one throws. */
  set(fields: Record<string, unknown>): void;
  /** Takes it out of the world. */
  remove(): void;
  /** Whether it is being slid, flung, or walked along a path. */
  readonly moving: boolean;
  /**
   * Slides it to a place over some seconds, lifting `hop` meters on the way; an object also turns
   * and tips it as it goes (`{ at?, turn?, tilt?, lean? }`, degrees).
   */
  slide(to: readonly [number, number, number] | Slide, seconds?: number, done?: () => void, hop?: number): void;
  /** Flings it at a velocity in m/s; after `seconds` it is removed, or `done` is called. */
  fling(velocity: readonly [number, number, number], options?: { seconds?: number; gravity?: number; done?: () => void }): void;
  /**
   * Walks it along places at a speed in m/s, or along a path (the path or its id): onward from
   * where it stands, `side` meters to the right of the middle.
   */
  follow(along: readonly (readonly [number, number, number])[] | ThingHandle | string, speed: number, options?: { loop?: boolean; side?: number; done?: () => void }): void;
  /** A path's place `share` of the way along it, 0 to 1 (round again on a closed one), `side` meters to the right. */
  along(share: number, side?: number): Place;
  /** Where a place lies against a path: how far along, 0 to 1, and how many meters off its middle, right positive. */
  locate(place: readonly [number, number, number]): Located;
  /** Stops it where it is. */
  stop(): void;
  /**
   * Rolls it as a ball at `[x, z]` m/s ({@link Motions}): `done` hears `null` as it comes to rest, or the
   * place of `into` it went in, and `hit` each thing it bounces off. A velocity of `[0, 0]` leaves it
   * waiting to be knocked.
   */
  roll(velocity: readonly [number, number] | readonly [number, number, number], options?: RollOptions): void;
}

/** A place a ball can go into: a thing (by its footprint) or `[x, z, radius]`. */
export type RollTarget = ThingHandle | readonly [number, number, number];

/** How a rolled thing behaves. */
export interface RollOptions {
  /** m/s of speed lost each second. */
  friction?: number;
  /** The share of speed kept off a wall or a ball, 0 to 1. */
  bounce?: number;
  into?: RollTarget | readonly RollTarget[];
  done?: (into: RollTarget | null) => void;
  hit?: (thing: ThingHandle) => void;
}

/** The player, as a script sees it. */
export interface Slide {
  at?: readonly [number, number, number];
  turn?: number;
  tilt?: number;
  lean?: number;
}

export interface PlayerHandle {
  /** Where the player's feet are, `[x, y, z]`. */
  readonly at: [number, number, number];
  /** Its ground speed in meters per second. */
  readonly speed: number;
  /** Whether it stands on something. */
  readonly grounded: boolean;
  /** Puts it at a place; it falls from there onto what is under it. */
  place(x: number, y: number, z: number): void;
  /** Throws it upward at a speed in meters per second, as a jump pad. */
  launch(speed: number): void;
  /** How far it is, from its middle, from a thing's middle or a point. */
  distanceTo(target: ThingHandle | readonly [number, number, number]): number;
  /**
   * Which way it faces in degrees, as a thing's `turn`: 0 is toward the viewer (+z), 90 toward +x.
   * From the eyes it is where the view looks.
   */
  readonly facing: number;
  /**
   * Makes these things its body, drawn in place of the figure: built around `[0, 0, 0]` facing +z,
   * they stay with the player and turn as it does, and are walked through. An empty list takes them off.
   */
  wear(parts: readonly ThingHandle[]): void;
}

/** A sound a script started. */
export interface SoundHandle {
  /** Whether it is playing. */
  readonly playing: boolean;
  /** Stops it. */
  stop(): void;
}

/** A hit a script hears of. */
export interface Hit {
  thing: ThingHandle;
  /** Where it was met, `[x, y, z]`. */
  at: [number, number, number];
  /** How far from the player's eye, in meters. */
  distance: number;
  /** The health it took; 0 for a photograph. */
  damage: number;
}

/** What lies under a screen position. */
export interface Picked {
  entry: Entry | null;
  at: [number, number, number];
}

/** What a playtest's solver asks for next. */
/** A place, a thing, or the player. */
export type Somewhere = 'player' | ThingHandle | PlayerHandle | readonly [number, number, number];

/** Where the pointer meets the upright or level plane at `x`, `y`, or `z`, or `null` where it cannot. */
export type OnPlane = (plane: { x?: number; y?: number; z?: number }) => [number, number, number] | null;

export interface CameraHandle {
  readonly at: [number, number, number];
  /** A unit vector the way it looks. */
  readonly direction: [number, number, number];
  /**
   * Turns it to a thing or a place: for some seconds and then back, or, with none, to stay (from the
   * eyes the player then faces it). A flat view pans instead.
   */
  look(target: ThingHandle | readonly [number, number, number], seconds?: number): void;
  /** Shakes it, `strength` meters, dying away over `seconds`. */
  shake(strength?: number, seconds?: number): void;
}

export interface SolveMove {
  /** A thing, a screen place `[x, y]` as fractions, or a world place `[x, y, z]`. */
  tap?: string | ThingHandle | [number, number] | [number, number, number];
  /** A thing to drag, and what to drop it on. */
  drag?: [string | ThingHandle, string | ThingHandle | [number, number, number]];
  /** A keyboard key's `code` to press. */
  key?: string;
  /** A button's or a choice's label to press. */
  button?: string;
  /** The stick, `[right, forward]`, held until the next answer. */
  move?: [number, number];
  /** A thing or place to move to, round what is solid; with `within`, it stops that near. */
  to?: string | ThingHandle | [number, number, number];
  within?: number;
  /** Whether the action is held and pressed. */
  fire?: boolean;
  /** Whether jump is pressed. */
  jump?: boolean;
}

/** What a script's `game` offers. */
export interface ScriptApi {
  /** A handle to a thing by id, or `null`. */
  thing(id: string): ThingHandle | null;
  /** Handles to every thing whose id starts with a prefix (every thing for none). */
  things(prefix?: string): ThingHandle[];
  /** Adds a thing; it is taken away with the script. */
  add(fields: Record<string, unknown>): ThingHandle;
  /** The player. */
  readonly player: PlayerHandle;
  /** Seconds of game time since the script started. */
  readonly time: number;
  /** Calls a function every frame with the seconds since the last one and the script's time. */
  onFrame(hook: (dt: number, time: number) => void): void;
  /** Calls a function when the player begins to touch a thing. */
  onTouch(hook: (thing: ThingHandle) => void): void;
  /** Calls a function each time the action is used. */
  onFire(hook: () => void): void;
  /** Calls a function when a shot reaches something with health, or the camera takes one. */
  onHit(hook: (hit: Hit) => void): void;
  /** Calls a function when something with health is brought down. */
  onKill(hook: (thing: ThingHandle) => void): void;
  /** What the crosshair covers now, or `null`. */
  aim(): { thing: ThingHandle | null; at: [number, number, number]; distance: number } | null;
  /** Shots left before a reload. */
  readonly ammo: number;
  /** Reloads. */
  reload(): void;
  /** Throws particles from a place: blood, sparks, dust, confetti, water, in any color. */
  burst(at: readonly [number, number, number], options?: { color?: string; count?: number; speed?: number; size?: number }): void;
  /** Leaves a splat on the ground at a place. */
  mark(at: readonly [number, number, number], options?: { color?: string; size?: number }): void;
  /** Shows large words in the middle of the screen. */
  banner(text: unknown, seconds?: number): void;
  /** Starts the game over. */
  restart(): void;
  /** Calls a function once, some seconds from now; returns a function that cancels it. */
  after(seconds: number, hook: () => void): () => void;
  /** Calls a function every so many seconds; returns a function that cancels it. */
  every(seconds: number, hook: () => void): () => void;
  /** Shows a line of text at the top of the screen for this script; an empty text hides it. */
  hud(text: unknown): void;
  /** The bytes of one of the game's files, or `null`. */
  file(name: string): ArrayBuffer | null;
  /** A named number on screen, with a bar where `max` is given; `null` takes it away. */
  stat(name: string, value: string | number | null, options?: { max?: number; color?: string }): void;
  /** A button on screen; a `null` label takes it away. */
  button(id: string, label: string | null, press?: () => void, options?: { key?: string }): void;
  /** Holds the game still with words and choices; a choice closes it and runs. */
  dialog(title: string, text?: string, choices?: Record<string, () => void>): void;
  /** Ends the round won, with words and a play-again button, whose title and label may be its own. */
  win(text?: string, options?: EndWords): void;
  /** Ends the round lost, as {@link ScriptApi.win} ends it won. */
  lose(text?: string, options?: EndWords): void;
  /** Calls a function on a swipe across the screen, or an arrow or W A S D key, with its way. */
  onSwipe(hook: (way: Way) => void): void;
  /** Calls a function when the player has fallen out of the world and is back at the start. */
  onFall(hook: () => void): void;
  /** A gauge the player works with the action or the screen (`meter.ts`); `done` hears how it ended. */
  meter(options: { type?: MeterKind; label?: string; zone?: [number, number]; speed?: number; seconds?: number }, done: (value: number, good: boolean) => void): void;
  /** Calls a function on a tap or click, with the thing under it and the place. */
  onTap(hook: (thing: ThingHandle | null, at: [number, number, number], on: OnPlane) => void): void;
  /**
   * Lets things be dragged: the function hears the thing let go, where the pointer is, and what it was dropped
   * on, the thing itself standing where it was lifted from; `false` leaves it there.
   */
  onDrag(hook: (thing: ThingHandle, at: [number, number, number], onto: ThingHandle | null) => unknown): void;
  /** Where the pointer is in the world, what it covers, and whether it is down. */
  readonly pointer: { at: [number, number, number] | null; thing: ThingHandle | null; down: boolean; on: OnPlane };
  /** The view: where it is, which way it looks, and turning or shaking it. */
  readonly camera: CameraHandle;
  /** The way round what is solid from one place (or thing, or `'player'`) to another, as the corners to walk to. */
  path(from: Somewhere, to: Somewhere): [number, number, number][];
  /** Whether nothing solid is between two places, things (at their heads), or `'player'`. */
  sees(from: Somewhere, to: Somewhere): boolean;
  /** Calls a function when a key goes down, with its `code`. */
  onKey(hook: (code: string) => void): void;
  /** Whether a key is held. */
  held(code: string): boolean;
  /** One player's stick and button on a shared keyboard: 1 is W A S D and Space, 2 the arrows and Enter. */
  control(player: 1 | 2): { x: number; y: number; fire: boolean };
  /** Calls a function when things whose ids start with `a` and with `b` (or `player`) begin to meet. */
  onCollide(a: string, b: string, hook: (first: ThingHandle, second: ThingHandle | null) => void): void;
  /** A number from 0 up to 1; a playtest plays the same ones every time. */
  random(): number;
  /** A list in random order. */
  shuffle<T>(list: readonly T[]): T[];
  /** Keeps a small value in the browser for the next visit. */
  save(key: string, value: unknown): void;
  /** A value kept by `save`, or `fallback`. */
  load(key: string, fallback?: unknown): unknown;
  /** Says how a good player plays, for a playtest: asked a few times a second for the next move. */
  solve(solver: () => SolveMove | null): void;
  /** Sound through Web Audio. */
  readonly sound: {
    /** Plays an audio file of the game's, once or looping, at a volume from 0 to 1. */
    play(name: string, options?: { loop?: boolean; volume?: number }): SoundHandle;
    /** Plays a short tone. */
    tone(frequency: number, seconds: number, volume?: number): void;
    /** Plays one of the game's own sounds ({@link Effect}): a hit, a bell, a register, a purr, or an action's. */
    effect(name: Effect): void;
  };
}

/** An end screen's own title and button, in place of the kit's in the game's language. */
export interface EndWords {
  title?: string;
  button?: string;
}

/** The way each key swipes. */
const SWIPE_KEYS: Readonly<Record<string, Way>> = {
  ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', KeyA: 'left', KeyD: 'right', KeyW: 'up', KeyS: 'down',
};

/** A thing worn by the player, and where it was built around the middle. */
interface Worn {
  entry: Entry;
  at: readonly [number, number, number];
}

/** A timer a script set. */
interface Timer {
  due: number;
  every: number;
  hook: () => void;
}

/** A script as it runs. */
interface Running {
  name: string;
  code: string;
  token: number;
  started: number;
  frameHooks: ((dt: number, time: number) => void)[];
  touchHooks: ((thing: ThingHandle) => void)[];
  fireHooks: (() => void)[];
  hitHooks: ((hit: Hit) => void)[];
  killHooks: ((thing: ThingHandle) => void)[];
  timers: Set<Timer>;
  hud: string;
  sounds: Set<{ stop: () => void }>;
  tapHooks: ((thing: ThingHandle | null, at: [number, number, number], on: OnPlane) => void)[];
  dragHooks: ((thing: ThingHandle, at: [number, number, number], onto: ThingHandle | null) => unknown)[];
  keyHooks: ((code: string) => void)[];
  swipeHooks: ((way: Way) => void)[];
  fallHooks: (() => void)[];
  collisions: { a: string; b: string; hook: (first: ThingHandle, second: ThingHandle | null) => void; met: Set<string> }[];
  meterDone: ((value: number, good: boolean) => void) | null;
  solver: (() => SolveMove | null) | null;
  added: number;
  stopped: boolean;
}

/** What the scripts need from the game. */
export interface ScriptWorld {
  /** The things. */
  props: Props;
  /** The simulation, the authority on the player. */
  sim: Simulation;
  /** The player's height. */
  height(): number;
  /** Seconds of game time. */
  time(): number;
  /** The HUD's element. */
  hud: HTMLElement;
  /** The action, what it leaves, the sounds, the creatures, and the view it aims through. */
  arms: Arms;
  effects: Effects;
  sounds: Sounds;
  life: Life;
  camera: OrbitCamera;
  /** The ways round what is solid. */
  nav: Nav;
  /** The camera's ray through a screen place: where it starts and its direction. */
  ray: (spot: Spot) => { from: [number, number, number]; along: [number, number, number] };
  /** The world's solid shape now. */
  world(): World;
  /** Starts the game over. */
  restart(): void;
  /** The screen's pieces, and the motion the game carries out. */
  screen: Screen;
  motions: Motions;
  /** What lies under a screen position, looking past one thing. */
  pick: (spot: Spot, past: Entry | null) => Picked;
  /** The pointer's place on screen and whether it is down. */
  pointer: () => { at: Spot; down: boolean };
  /** The keys held. */
  keys: () => ReadonlySet<string>;
  /** A number from 0 up to 1. */
  random: () => number;
  /** What the last visits kept, and keeping more. */
  memory: Map<string, unknown>;
  remember: () => void;
}

/** The fields a script gave, one left `undefined` counting as not given. */
function given(fields: Record<string, unknown>): Record<string, unknown> {
  return Object.fromEntries(Object.entries(fields).filter(([, value]) => value !== undefined));
}

/** Whether `slide` was given the object form. */
function isSlide(to: readonly [number, number, number] | Slide): to is Slide {
  return !Array.isArray(to);
}

/**
 * Says what an unknown failure was, in a sentence.
 *
 * @param error What was thrown.
 * @returns Its message.
 */
function describe(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

/**
 * Whether a script has been stopped, read afresh: a hook it just ran may have stopped it.
 *
 * @param script The script.
 * @returns `true` once it is stopped.
 */
function isStopped(script: Running): boolean {
  return script.stopped;
}

/**
 * A page error's message without what the browser puts before the script's own words.
 *
 * @param message The page's message, such as "Uncaught SyntaxError: Failed to execute 'append' on 'Element': Unexpected token '='".
 * @returns The script's part, such as "SyntaxError: Unexpected token '='".
 */
function plainMessage(message: string): string {
  return message.replace(/^Uncaught /, '').replace(/Failed to execute '\w+' on '\w+': /, '');
}

/**
 * Finds where in a script an error was thrown, from its stack.
 *
 * @param error What was thrown.
 * @returns The script's token and its line, or `null` where the stack names no script.
 */
function scriptLine(error: unknown): { token: number; line: number } | null {
  const stack = error instanceof Error ? (error.stack ?? '') : '';
  const found = new RegExp(`${SOURCE_PREFIX}(\\d+)\\.js:(\\d+)`).exec(stack);
  return found === null ? null : { token: Number(found[1]), line: Number(found[2]) - WRAPPER_LINES };
}

/**
 * Words a script gave, whatever it gave, cut to fit the screen.
 *
 * @param value The value.
 * @param most The most characters.
 * @returns The words.
 */
function words(value: unknown, most: number): string {
  return String(value).slice(0, most);
}

/**
 * Reads a place a script gave.
 *
 * @param at The place.
 * @returns Its three numbers.
 * @throws An `Error` where it is not three numbers.
 */
function triple(at: readonly number[]): [number, number, number] {
  const [x, y, z] = at;
  if (at.length !== 3 || !Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) {
    throw new Error('A place is three numbers: [x, y, z].');
  }
  return [x ?? 0, y ?? 0, z ?? 0];
}

/** The game's scripts, run and stopped as the manifest asks. */
export class ScriptHost {
  /** The scripts in manifest order, stopped ones included until the manifest drops them. */
  private running: Running[] = [];
  /** What the scripts ran into, by script name. */
  private readonly problems = new Map<string, GameProblem>();
  /** The refusals the last {@link ScriptHost.apply} reported, taken back at the next. */
  private refusals: GameProblem[] = [];
  /** The token the next script runs under. */
  private nextToken = 1;
  /** The script being loaded, which an error thrown while loading belongs to. */
  private loading: Running | null = null;
  /** The action's button, as the loop last read it, which works a gauge. */
  fireHeld = false;
  firePressed = false;
  private wasHeld = false;
  /** The thing being dragged, and where it was taken from. */
  private dragged: { entry: Entry; from: [number, number, number] } | null = null;
  /** Things the player touches now, so a touch hook fires once a touch. */
  private touching = new Set<Entry>();
  /** The audio context, made at the first sound. */
  private audio: AudioContext | null = null;
  /** Decoded audio files by name and size. */
  private readonly decoded = new Map<string, Promise<AudioBuffer>>();
  private readonly world: ScriptWorld;

  /**
   * Starts with no scripts.
   *
   * @param world What the scripts reach.
   */
  constructor(world: ScriptWorld) {
    this.world = world;
  }

  /** The names of the scripts running. */
  get names(): string[] {
    return this.running.filter((script) => !script.stopped).map((script) => script.name);
  }

  /** What the scripts ran into. */
  get reported(): GameProblem[] {
    return [...this.problems.values()];
  }

  /** The lines the scripts show. */
  get hudLines(): string[] {
    return this.running.filter((script) => !script.stopped && script.hud !== '').map((script) => script.hud);
  }

  /**
   * Runs the manifest's scripts: unchanged ones go on, changed ones restart, dropped ones stop.
   *
   * @param scripts The scripts, in manifest order.
   */
  apply(scripts: readonly GameScript[]): void {
    const next: Running[] = [];
    const kept = new Set<Running>();
    const seen = new Set<string>();
    const refused: GameProblem[] = [];
    const accepted: GameScript[] = [];
    for (const script of scripts) {
      if (seen.has(script.name)) {
        refused.push({ where: script.name, message: 'Two scripts share this name; the second does not run.' });
        continue;
      }
      seen.add(script.name);
      if (accepted.length >= SCRIPT_LIMITS.count) {
        refused.push({ where: script.name, message: `A game runs at most ${SCRIPT_LIMITS.count} scripts; this one does not run.` });
        continue;
      }
      if (new TextEncoder().encode(script.code).length > SCRIPT_LIMITS.bytes) {
        refused.push({ where: script.name, message: `A script is at most ${SCRIPT_LIMITS.bytes} bytes; this one does not run.` });
        continue;
      }
      accepted.push(script);
    }
    for (const script of accepted) {
      const same = this.running.find((old) => old.name === script.name && old.code === script.code);
      if (same !== undefined) {
        kept.add(same);
        next.push(same);
      } else {
        next.push(this.record(script));
      }
    }
    for (const old of this.running) {
      if (!kept.has(old)) {
        this.stop(old);
        this.problems.delete(old.name);
      }
    }
    for (const problem of this.refusals) {
      if (this.problems.get(problem.where) === problem) {
        this.problems.delete(problem.where);
      }
    }
    this.running = next;
    for (const script of next) {
      if (!kept.has(script)) {
        this.problems.delete(script.name);
        this.start(script);
      }
    }
    // After the starts, which clear their names' problems: a duplicate's refusal shares its name with the script that runs.
    this.refusals = refused.filter((problem) => !this.problems.has(problem.where));
    for (const problem of this.refusals) {
      this.problems.set(problem.where, problem);
    }
    this.renderHud();
  }

  /**
   * Starts every script over, as a new round does.
   *
   * @param reset Puts the game back, called once every script and its things are gone and before any starts.
   */
  restart(reset: () => void): void {
    const scripts = this.running.map((script) => ({ name: script.name, code: script.code }));
    this.apply([]);
    this.touching.clear();
    reset();
    this.apply(scripts);
  }

  /** The falls the scripts have heard of. */
  private falls = 0;
  /** What the player wears, and the script that put it on. */
  private parts: Worn[] = [];
  private wearer = '';

  /** How many things the player wears. */
  get worn(): number {
    return this.parts.length;
  }

  /**
   * Puts what the player wears where it is, turned as it faces.
   *
   * @param x The player's x.
   * @param y The height of its feet.
   * @param z Its z.
   * @param yaw Which way it faces, in radians.
   */
  dress(x: number, y: number, z: number, yaw: number): void {
    const [cos, sin] = [Math.cos(yaw), Math.sin(yaw)];
    for (const { entry, at } of this.parts) {
      if (entry.removed) {
        continue;
      }
      entry.heading = yaw + (entry.thing.turn * Math.PI) / 180;
      this.world.props.move(entry, x + at[0] * cos + at[2] * sin, y + at[1], z + at[2] * cos - at[0] * sin, this.world.time());
    }
  }

  /** Tells the scripts a swipe or a key swiped. */
  private emitSwipe(way: Way): void {
    this.emit((script) => {
      for (const hook of script.swipeHooks) {
        hook(way);
      }
    });
  }

  /** Tells the scripts the action was used. */
  emitFire(): void {
    this.emit((script) => {
      for (const hook of script.fireHooks) {
        hook();
      }
    });
  }

  /** Tells the scripts of a hit. */
  emitHit(entry: Entry, at: Vector, distance: number, damage: number): void {
    this.emit((script) => {
      for (const hook of script.hitHooks) {
        hook({ thing: this.handle(entry, script.name), at: [...at], distance, damage });
      }
    });
  }

  /** Tells the scripts something was brought down. */
  emitDown(entry: Entry): void {
    this.emit((script) => {
      for (const hook of script.killHooks) {
        hook(this.handle(entry, script.name));
      }
    });
  }

  /** Whether the game plays with the pointer: a script hears taps or drags. */
  get pointed(): boolean {
    return this.running.some((script) => !script.stopped && (script.tapHooks.length > 0 || script.dragHooks.length > 0));
  }

  /** The first running script's solver, for a playtest. */
  solve(): SolveMove | null {
    let move: SolveMove | null = null;
    this.emit((script) => {
      move ??= script.solver?.() ?? null;
    });
    return move;
  }

  /** Whether any script says how to play it. */
  get solvable(): boolean {
    return this.running.some((script) => !script.stopped && script.solver !== null);
  }

  /** Tells the scripts a key went down. */
  emitKey(code: string): void {
    this.emit((script) => {
      for (const hook of script.keyHooks) {
        hook(code);
      }
    });
    const way = SWIPE_KEYS[code];
    if (way !== undefined) {
      this.emitSwipe(way);
    }
  }

  /**
   * Carries out what the pointer did: a tap is told, and a drag carries the thing it began on.
   *
   * @param act The act.
   */
  point(act: PointerAct): void {
    const { pick, motions, props } = this.world;
    if (act.kind === 'swipe') {
      this.emitSwipe(act.way);
    } else if (act.kind === 'tap') {
      const found = pick(act.at, null);
      this.emit((script) => {
        for (const hook of script.tapHooks) {
          hook(found.entry === null ? null : this.handle(found.entry, script.name), [...found.at], this.onPlane(act.at));
        }
      });
    } else if (act.kind === 'grab') {
      const { entry } = pick(act.at, null);
      if (entry !== null && this.running.some((script) => !script.stopped && script.dragHooks.length > 0)) {
        motions.stop(entry);
        this.dragged = { entry, from: [...entry.place] };
      }
    } else if (this.dragged !== null) {
      const { entry, from } = this.dragged;
      this.dragged = null;
      if (entry.removed) {
        return;
      }
      const found = pick(act.to, entry);
      const at: [number, number, number] = [found.at[0], from[1], found.at[2]];
      // A box, since a hook answers from inside a closure.
      const verdict = { taken: true };
      // Hooks see it where it was lifted from, so a shot reads its own start under a finger and in a playtest alike.
      props.move(entry, from[0], from[1], from[2], this.world.time());
      this.emit((script) => {
        for (const hook of script.dragHooks) {
          const onto = found.entry === null ? null : this.handle(found.entry, script.name);
          if (hook(this.handle(entry, script.name), [...found.at], onto) === false) {
            verdict.taken = false;
          }
        }
      });
      // Asked afresh, since a hook may have removed it.
      if (props.entries.get(entry.thing.id) === entry && !motions.busy(entry)) {
        const [x, y, z] = verdict.taken ? at : from;
        props.move(entry, x, y, z, this.world.time());
      }
    }
  }

  /** Keeps the dragged thing under the pointer. */
  private carry(): void {
    if (this.dragged === null || this.dragged.entry.removed) {
      return;
    }
    const { entry, from } = this.dragged;
    const found = this.world.pick(this.world.pointer().at, entry);
    this.world.props.move(entry, found.at[0], from[1] + 0.4, found.at[2], this.world.time());
  }

  /** Calls the collision hooks for every pair that began to meet. */
  private collide(): void {
    const { props, sim } = this.world;
    const box = (entry: Entry): Reach => {
      const [x, y, z] = props.placeOf(entry);
      const [width, height, depth] = entry.thing.size;
      const flat = entry.thing.shape === 'animal' && entry.down ? 0.3 : 1;
      return { x, y: y + (height * flat) / 2, z, halfX: (Math.max(width, depth) * 0.45), halfY: (height * flat) / 2, halfZ: (Math.max(width, depth) * 0.45) };
    };
    const tall = this.world.height();
    const r = footprintRadius(tall);
    const player: Reach = { x: sim.x, y: sim.y + tall / 2, z: sim.z, halfX: r, halfY: tall / 2, halfZ: r };
    const named = (prefix: string): Entry[] => [...props.entries.values()].filter((entry) => !entry.hidden && !entry.down && entry.thing.id.startsWith(prefix) && entry.thing.shape !== 'path');
    this.emit((script) => {
      for (const collision of script.collisions) {
        const now = new Set<string>();
        const others = collision.b === 'player' ? [null] : named(collision.b);
        for (const first of named(collision.a)) {
          const reach = box(first);
          for (const second of others) {
            if (second === first || !meet(reach, second === null ? player : box(second))) {
              continue;
            }
            const key = `${first.thing.id}|${second?.thing.id ?? 'player'}`;
            now.add(key);
            if (!collision.met.has(key) && !first.removed && second?.removed !== true && !isStopped(script)) {
              collision.hook(this.handle(first, script.name), second === null ? null : this.handle(second, script.name));
            }
          }
        }
        collision.met = now;
      }
    });
  }

  /** Calls hooks of every running script, one that throws being stopped. */
  private emit(call: (script: Running) => void): void {
    for (const script of this.running) {
      if (!script.stopped) {
        try {
          call(script);
        } catch (error) {
          this.fail(script, error);
        }
      }
    }
  }

  /**
   * Makes the record of a script about to start.
   *
   * @param script The script.
   * @returns Its record.
   */
  private record(script: GameScript): Running {
    const token = this.nextToken;
    this.nextToken += 1;
    return {
      name: script.name,
      code: script.code,
      token,
      started: this.world.time(),
      frameHooks: [],
      touchHooks: [],
      fireHooks: [],
      hitHooks: [],
      killHooks: [],
      timers: new Set(),
      hud: '',
      sounds: new Set(),
      tapHooks: [],
      dragHooks: [],
      keyHooks: [],
      swipeHooks: [],
      fallHooks: [],
      collisions: [],
      meterDone: null,
      solver: null,
      added: 0,
      stopped: false,
    };
  }

  /**
   * Runs a script's code through an inline script element, which the frame's policy allows where
   * it allows no `eval`.
   *
   * @param script The script's record.
   */
  private start(script: Running): void {
    const api = this.api(script);
    // A box rather than a local, since the gate below sets it from a callback.
    const run = { done: false };
    Reflect.set(window, SCRIPT_GATE, (token: unknown, body: unknown) => {
      if (token !== script.token || typeof body !== 'function' || run.done) {
        return;
      }
      run.done = true;
      try {
        Reflect.apply(body, undefined, [api]);
      } catch (error) {
        this.fail(script, error);
      }
    });
    const element = document.createElement('script');
    element.text = `(0, globalThis[${JSON.stringify(SCRIPT_GATE)}])(${script.token}, function (game) { "use strict";\n${script.code}\n});\n//# sourceURL=${SOURCE_PREFIX}${script.token}.js`;
    this.loading = script;
    document.body.append(element);
    this.loading = null;
    element.remove();
    Reflect.deleteProperty(window, SCRIPT_GATE);
    if (!run.done && !script.stopped) {
      this.fail(script, new Error('Its code could not be read.'));
    }
    script.started = this.world.time();
  }

  /**
   * Claims an error the page reports for the script it came from, which is then stopped.
   *
   * A syntax error while a script loads is reported this way, as is anything a script's callback
   * throws outside a hook (a sound's decoding, say).
   *
   * @param error What was thrown, where the page has it.
   * @param message The page's message.
   * @param file The page's file name for it.
   * @param line The page's line for it.
   * @returns `true` where the error was a script's.
   */
  claim(error: unknown, message: string, file: string, line: number): boolean {
    if (this.loading !== null) {
      // A syntax error is reported at the line of the script element's own text, whatever the file says.
      this.stopWith(this.loading, plainMessage(message), line > 0 ? line - WRAPPER_LINES : null);
      return true;
    }
    const fromFile = new RegExp(`${SOURCE_PREFIX}(\\d+)\\.js`).exec(file);
    const where = scriptLine(error) ?? (fromFile === null ? null : { token: Number(fromFile[1]), line: line - WRAPPER_LINES });
    const script = where === null ? undefined : this.running.find((candidate) => candidate.token === where.token);
    if (where === null || script === undefined) {
      return false;
    }
    if (!script.stopped) {
      this.stopWith(script, error instanceof Error ? error.message : plainMessage(message), where.line);
    }
    return true;
  }

  /**
   * Stops a script that threw and names it.
   *
   * @param script The script.
   * @param error What it threw.
   */
  private fail(script: Running, error: unknown): void {
    const where = scriptLine(error);
    this.stopWith(script, describe(error), where !== null && where.token === script.token ? where.line : null);
  }

  /**
   * Stops a script and names the reason.
   *
   * @param script The script.
   * @param message Why.
   * @param line The line of its code it failed at, if known.
   */
  private stopWith(script: Running, message: string, line: number | null): void {
    const at = line === null || line < 1 ? '' : ` at line ${line}`;
    this.problems.set(script.name, { where: script.name, message: `The script stopped${at}: ${message}` });
    this.stop(script);
    this.renderHud();
  }

  /**
   * Stops a script and takes away everything it added.
   *
   * @param script The script.
   */
  private stop(script: Running): void {
    script.stopped = true;
    script.frameHooks = [];
    script.touchHooks = [];
    script.fireHooks = [];
    script.hitHooks = [];
    script.killHooks = [];
    script.timers.clear();
    script.hud = '';
    script.tapHooks = [];
    script.dragHooks = [];
    script.keyHooks = [];
    script.swipeHooks = [];
    script.fallHooks = [];
    if (this.wearer === script.name) {
      this.parts = [];
    }
    script.collisions = [];
    script.meterDone = null;
    script.solver = null;
    this.world.motions.removeOwned(script.name);
    this.world.screen.removeOwned(script.name);
    for (const sound of script.sounds) {
      sound.stop();
    }
    script.sounds.clear();
    this.world.props.removeOwned(script.name);
  }

  /**
   * Runs one frame of every script: frame hooks, timers, then touch hooks.
   *
   * @param dt Seconds since the last frame.
   */
  frame(dt: number): void {
    const now = this.world.time();
    if (this.falls !== this.world.sim.falls) {
      this.falls = this.world.sim.falls;
      this.emit((script) => {
        for (const hook of script.fallHooks) {
          hook();
        }
      });
    }
    for (const script of this.running) {
      if (script.stopped) {
        continue;
      }
      try {
        for (const hook of script.frameHooks) {
          hook(dt, now - script.started);
          if (isStopped(script)) {
            break;
          }
        }
        for (const timer of [...script.timers]) {
          if (isStopped(script) || timer.due > now) {
            continue;
          }
          if (timer.every > 0) {
            timer.due = Math.max(timer.due + timer.every, now);
          } else {
            script.timers.delete(timer);
          }
          timer.hook();
        }
      } catch (error) {
        this.fail(script, error);
      }
    }
    this.carry();
    this.world.motions.step(dt, (owner, done) => {
      const script = this.running.find((candidate) => candidate.name === owner && !candidate.stopped);
      if (script !== undefined) {
        try {
          done();
        } catch (error) {
          this.fail(script, error);
        }
      }
    }, this.world.world().spawn);
    this.collide();
    this.touch();
    this.gauge(dt);
    this.renderHud();
  }

  /** Moves a script's gauge with the action's button, the pointer, or Space. */
  private gauge(dt: number): void {
    const { screen } = this.world;
    for (const script of this.running) {
      const meter = script.stopped ? null : screen.meterOf(script.name);
      if (meter === null) {
        continue;
      }
      const held = this.world.pointer().down || this.world.keys().has('Space') || this.fireHeld;
      const result = meter.step(dt, held, (held && !this.wasHeld) || this.firePressed);
      this.wasHeld = held;
      if (result !== null) {
        screen.dropGauge(script.name);
        const done = script.meterDone;
        try {
          done?.(result.value, result.good);
        } catch (error) {
          this.fail(script, error);
        }
      }
    }
    this.firePressed = false;
  }

  /** Where a screen place meets a plane, as an `onTap` hook and `game.pointer` are told. */
  private onPlane(spot: Spot): OnPlane {
    return (plane) => {
      const { from, along } = this.world.ray(spot);
      const axis = plane.x !== undefined ? 0 : plane.y !== undefined ? 1 : 2;
      const share = (([plane.x, plane.y, plane.z][axis] ?? Number.NaN) - from[axis]) / along[axis];
      return Number.isFinite(share) && share > 0 ? [from[0] + along[0] * share, from[1] + along[1] * share, from[2] + along[2] * share] : null;
    };
  }

  /**
   * Tells the touch hooks a creature reached the player, which stops an arm's length off and so
   * never walks into them.
   *
   * @param entry The creature.
   */
  bitten(entry: Entry): void {
    this.touched(entry);
  }

  private touched(entry: Entry): void {
    for (const script of this.running) {
      if (script.stopped || entry.removed) {
        continue;
      }
      try {
        for (const hook of script.touchHooks) {
          hook(this.handle(entry, script.name));
        }
      } catch (error) {
        this.fail(script, error);
      }
    }
  }

  /** Calls the touch hooks for every thing the player began to touch this frame. */
  private touch(): void {
    if (!this.running.some((script) => !script.stopped && script.touchHooks.length > 0)) {
      this.touching.clear();
      return;
    }
    const { sim, props } = this.world;
    const r = footprintRadius(this.world.height()) + 0.05;
    const top = sim.y + this.world.height();
    const now = new Set<Entry>();
    for (const entry of props.entries.values()) {
      if (entry.hidden || entry.thing.shape === 'light' || entry.thing.shape === 'path') {
        continue;
      }
      const [x, y, z] = props.placeOf(entry);
      const box = columnOf(entry.thing, x, y, z, FLOOR_TOP);
      if (sim.x + r > box.x0 && sim.x - r < box.x1 && sim.z + r > box.z0 && sim.z - r < box.z1 && sim.y <= box.top + 0.05 && top >= box.bottom) {
        now.add(entry);
      }
    }
    const began = [...now].filter((entry) => !this.touching.has(entry));
    this.touching = now;
    for (const entry of began) {
      this.touched(entry);
    }
  }

  /** Shows the scripts' lines. */
  private renderHud(): void {
    const text = this.hudLines.join('\n');
    if (this.world.hud.textContent !== text) {
      this.world.hud.textContent = text;
      this.world.hud.classList.toggle('on', text !== '');
    }
  }

  /**
   * Makes a handle to a thing for a script.
   *
   * @param entry The thing's entry.
   * @returns The handle.
   */
  private handle(entry: Entry, by: string): ThingHandle {
    // Motion ends with the script that asked for it.
    const owner = (): string => by;
    const { props } = this.world;
    const time = (): number => this.world.time();
    const read = (fields: Record<string, unknown>): Thing => this.read(fields, entry);
    const { motions } = this.world;
    const course = (of: Entry): Course => {
      if (of.thing.shape !== 'path') {
        throw new Error(`${of.thing.id} is not a path.`);
      }
      return courseOf(of.thing);
    };
    const walk = (along: unknown, side: number): Vector[] => {
      if (Array.isArray(along) && along.length > 0) {
        return along.map(triple);
      }
      const id = typeof along === 'string' ? along : typeof along === 'object' && along !== null && 'id' in along ? along.id : null;
      const path = typeof id === 'string' ? props.entries.get(id) : undefined;
      if (path === undefined) {
        throw new Error('follow takes a list of places, or a path or its id, and a speed.');
      }
      return course(path).onward(props.placeOf(entry), side);
    };
    const hurt = (damage: number): void => {
      if (this.world.life.hurt(entry, damage, [0, 0])) {
        this.world.arms.fallen += 1;
        this.world.sounds.play('down');
        this.emitDown(entry);
      }
    };
    return {
      id: entry.thing.id,
      name: nameOf(entry.thing, this.world.arms.play.kit.names),
      get health(): number {
        return entry.health;
      },
      get down(): boolean {
        return entry.down;
      },
      hurt(damage: number): void {
        if (!Number.isFinite(damage)) {
          throw new Error('Damage is a number.');
        }
        if (!entry.removed) {
          hurt(Math.max(0, damage));
        }
      },
      get at(): [number, number, number] {
        return [...entry.place];
      },
      set at(value: [number, number, number]) {
        const [x, y, z] = value;
        if (![x, y, z].every((item) => typeof item === 'number' && Number.isFinite(item))) {
          throw new Error('A place is three numbers: [x, y, z].');
        }
        if (!entry.removed) {
          props.move(entry, x, y, z, time());
        }
      },
      get visible(): boolean {
        return !entry.hidden;
      },
      set visible(value: boolean) {
        if (!entry.removed) {
          props.hide(entry, !value);
        }
      },
      get removed(): boolean {
        return entry.removed;
      },
      get(field: string): unknown {
        const value: unknown = Reflect.get(entry.thing, field);
        return structuredClone(value);
      },
      set(fields: Record<string, unknown>): void {
        if (entry.removed) {
          return;
        }
        const next = read(changedFields(entry.thing, given(fields)));
        props.change(entry, next);
      },
      remove(): void {
        if (!entry.removed) {
          motions.stop(entry);
          props.remove(entry);
        }
      },
      get moving(): boolean {
        return motions.busy(entry);
      },
      slide(to: readonly [number, number, number] | Slide, seconds = 0.25, done?: () => void, hop = 0): void {
        if (entry.removed) {
          return;
        }
        const angles: Partial<Angles> = {};
        let at: readonly number[] = entry.place;
        if (isSlide(to)) {
          at = to.at ?? at;
          for (const key of ['turn', 'tilt', 'lean'] as const) {
            const value = to[key];
            if (value !== undefined) {
              if (!Number.isFinite(value)) {
                throw new Error(`slide takes ${key} as a number of degrees.`);
              }
              angles[key] = value;
            }
          }
        } else {
          at = to;
        }
        motions.slide(owner(), entry, triple(at), Math.max(0, seconds), hop, done ?? null, angles);
      },
      fling(velocity: readonly [number, number, number], options: { seconds?: number; gravity?: number; done?: () => void } = {}): void {
        if (!entry.removed) {
          motions.fling(owner(), entry, triple(velocity), options.seconds ?? 3, options.gravity ?? 0, options.done ?? null);
        }
      },
      follow(along: unknown, speed: number, options: { loop?: boolean; side?: number; done?: () => void } = {}): void {
        if (!Number.isFinite(speed)) {
          throw new Error('follow takes a list of places, or a path or its id, and a speed.');
        }
        const places = walk(along, options.side ?? 0);
        if (!entry.removed) {
          motions.follow(owner(), entry, places, Math.max(0, speed), options.loop === true, options.done ?? null);
        }
      },
      along(share: number, side = 0): Place {
        const path = course(entry);
        return path.at(share * path.length, side);
      },
      locate(place: readonly [number, number, number]): Located {
        return course(entry).locate(triple(place));
      },
      stop(): void {
        motions.stop(entry);
      },
      roll: (velocity: readonly number[], options: RollOptions = {}): void => {
        const vx = velocity[0];
        const vz = velocity[velocity.length - 1];
        const { friction = 3, bounce = 0.8, into = [], done, hit } = options;
        if (vx === undefined || vz === undefined || ![vx, vz, friction, bounce].every(Number.isFinite)) {
          throw new Error('roll takes [x, z] in m/s, and numbers for friction and bounce.');
        }
        if (entry.removed) {
          return;
        }
        const targets: readonly RollTarget[] = isTarget(into) ? [into] : into;
        const holes = targets.map((target): Hole => {
          if (isPlace(target)) {
            const [x, z, radius] = target;
            return () => ({ x, z, radius });
          }
          const hole = props.entries.get(target.id);
          if (hole === undefined) {
            throw new Error(`roll: nothing has the id "${target.id}" to go into.`);
          }
          return () => {
            const [x, , z] = props.placeOf(hole);
            return { x, z, radius: Math.max(hole.thing.size[0], hole.thing.size[2]) / 2 };
          };
        });
        motions.roll(owner(), entry, {
          velocity: [Math.min(60, Math.max(-60, vx)), Math.min(60, Math.max(-60, vz))],
          friction: Math.max(0, friction),
          bounce: Math.min(1, Math.max(0, bounce)),
          into: holes,
          done: done === undefined ? null : (index) => {
            done(index === null ? null : (targets[index] ?? null));
          },
          hit: hit === undefined ? null : (thing) => {
            hit(this.handle(thing, owner()));
          },
        });
      },
    };
  }

  /**
   * Reads a thing's fields for a script, as strictly as the world's: anything wrong throws, so the
   * script's author sees it.
   *
   * @param fields The fields.
   * @param entry The entry they change, or `null` for a new thing.
   * @returns The thing.
   * @throws An `Error` naming the first field that is wrong, or a limit the change passes.
   */
  private read(fields: Record<string, unknown>, entry: Entry | null): Thing {
    const problems: GameProblem[] = [];
    const taken = new Set(entry === null ? this.world.props.entries.keys() : []);
    const thing = readThing(fields, problems, taken);
    // A field the shape has no use for is ignored here as in the world, so one set of fields serves several shapes.
    const first = problems.find((problem) => !problem.message.includes(DOES_NOT_APPLY));
    if (thing === null || first !== undefined) {
      throw new Error(first?.message ?? 'The thing could not be read.');
    }
    if (isLit(thing) && (entry === null || !isLit(entry.thing))) {
      const lights = [...this.world.props.entries.values()].filter((other) => isLit(other.thing)).length;
      if (lights >= LIMITS.lights) {
        throw new Error(`The world has at most ${LIMITS.lights} lights.`);
      }
    }
    return thing;
  }

  /**
   * Makes a script's `game`.
   *
   * @param script The script.
   * @returns Its API, every effect recorded on the script so stopping it takes them away.
   */
  private api(script: Running): ScriptApi {
    const { props, sim, arms, effects, sounds, camera, nav, ray } = this.world;
    const world = (): World => this.world.world();
    const onPlane = (spot: Spot): OnPlane => this.onPlane(spot);
    /** A place for a thing, the player, or a place: `up` of a thing's or the player's height above its feet. */
    const point = (target: unknown, up: number): [number, number, number] => {
      if (target === 'player' || target === player) {
        return [sim.x, sim.y + this.world.height() * up, sim.z];
      }
      if (typeof target === 'object' && target !== null && 'id' in target && typeof target.id === 'string') {
        const entry = props.entries.get(target.id);
        if (entry !== undefined) {
          const [x, y, z] = props.placeOf(entry);
          return [x, y + entry.thing.size[1] * up, z];
        }
      }
      return triple(Array.isArray(target) ? target.map(Number) : []);
    };
    const restart = (): void => {
      // After the frame that asked: restarting takes every script down, the one asking included.
      queueMicrotask(() => {
        this.world.restart();
      });
    };
    const place = triple;
    const { screen, pick, pointer, keys, memory } = this.world;
    const own = (entry: Entry): ThingHandle => this.handle(entry, script.name);
    const listen = <T>(list: T[], hook: T, name: string): void => {
      if (typeof hook !== 'function') {
        throw new Error(`${name} takes a function.`);
      }
      list.push(hook);
    };
    const time = (): number => this.world.time();
    const height = (): number => this.world.height();
    const handle = own;
    const read = (fields: Record<string, unknown>): Thing => this.read(fields, null);
    const hud = (): void => {
      this.renderHud();
    };
    const play = (name: string, loop: boolean, volume: number): SoundHandle => this.play(script, name, loop, volume);
    const tone = (frequency: number, seconds: number, volume: number): void => {
      this.tone(script, frequency, seconds, volume);
    };
    const player: PlayerHandle = {
      get at(): [number, number, number] {
        return [sim.x, sim.y, sim.z];
      },
      get speed(): number {
        return sim.speed;
      },
      get grounded(): boolean {
        return sim.grounded;
      },
      get facing(): number {
        const yaw = camera.perspective === 'first' ? camera.yaw : sim.yaw;
        return Math.round((Math.atan2(Math.sin(yaw), Math.cos(yaw)) * 180) / Math.PI);
      },
      wear: (parts: readonly ThingHandle[]): void => {
        const given: unknown = parts;
        if (!Array.isArray(given)) {
          throw new Error('wear takes a list of things.');
        }
        this.wearer = script.name;
        this.parts = parts.flatMap((part) => {
          const entry = props.entries.get(part.id);
          if (entry === undefined) {
            return [];
          }
          // Walked through, or the player would stand inside its own body.
          entry.thing.solid = false;
          return [{ entry, at: [...entry.place] }];
        });
      },
      place(x: number, y: number, z: number): void {
        if (![x, y, z].every(Number.isFinite)) {
          throw new Error('A place is three numbers: x, y, z.');
        }
        sim.place(x, y, z);
      },
      launch(speed: number): void {
        if (!Number.isFinite(speed)) {
          throw new Error('A launch speed is a number.');
        }
        sim.launch(Math.min(60, Math.max(0, speed)));
      },
      distanceTo(target: ThingHandle | readonly [number, number, number]): number {
        const middle = sim.y + height() / 2;
        let point: readonly number[];
        if (Array.isArray(target)) {
          point = target;
        } else if ('id' in target) {
          const entry = props.entries.get(target.id);
          const [x, y, z] = entry === undefined ? target.at : props.placeOf(entry);
          point = [x, y + (entry?.thing.size[1] ?? 0) / 2, z];
        } else {
          throw new Error('distanceTo takes a thing or [x, y, z].');
        }
        return Math.hypot(sim.x - (point[0] ?? 0), middle - (point[1] ?? 0), sim.z - (point[2] ?? 0));
      },
    };
    const random = (): number => this.world.random();
    /** An end screen's words: the script's, else the kit's in the game's language. */
    const ending = (outcome: Outcome, text: unknown, options: EndWords): Ending => {
      const { kit } = arms.play;
      return {
        title: words(options.title ?? (outcome === 'won' ? kit.won : kit.lost), 80),
        text: words(text, 200),
        button: words(options.button ?? kit.playAgain, 40),
      };
    };
    /** Runs a callback the screen handed back, a throw stopping the script as one in a hook does. */
    const run = (hook: () => void): void => {
      if (!script.stopped) {
        try {
          hook();
        } catch (error) {
          this.fail(script, error);
        }
      }
    };
    const timer = (seconds: number, hook: () => void, every: boolean): (() => void) => {
      if (!Number.isFinite(seconds) || typeof hook !== 'function') {
        throw new Error('A timer takes seconds and a function.');
      }
      const entry: Timer = { due: time() + Math.max(0, seconds), every: every ? Math.max(1 / 60, seconds) : 0, hook };
      script.timers.add(entry);
      return () => {
        script.timers.delete(entry);
      };
    };
    return {
      thing(id: string): ThingHandle | null {
        const entry = props.entries.get(id);
        return entry === undefined ? null : handle(entry);
      },
      things(prefix = ''): ThingHandle[] {
        return [...props.entries.values()].filter((entry) => entry.thing.id.startsWith(prefix)).map(handle);
      },
      add(fields: Record<string, unknown>): ThingHandle {
        if (props.entries.size >= LIMITS.things) {
          throw new Error(`The world holds at most ${LIMITS.things} things.`);
        }
        script.added += 1;
        const id = typeof fields.id === 'string' ? fields.id : `${script.name}-${script.added}`.replace(/[^A-Za-z0-9_-]/g, '-').slice(0, 40);
        const thing = read({ shape: 'box', ...given(fields), id });
        return handle(props.add(thing, script.name));
      },
      player,
      get time(): number {
        return time() - script.started;
      },
      onFrame(hook: (dt: number, time: number) => void): void {
        if (typeof hook !== 'function') {
          throw new Error('onFrame takes a function.');
        }
        script.frameHooks.push(hook);
      },
      onTouch(hook: (thing: ThingHandle) => void): void {
        if (typeof hook !== 'function') {
          throw new Error('onTouch takes a function.');
        }
        script.touchHooks.push(hook);
      },
      onSwipe(hook: (way: Way) => void): void {
        listen(script.swipeHooks, hook, 'onSwipe');
      },
      onFall(hook: () => void): void {
        listen(script.fallHooks, hook, 'onFall');
      },
      onFire(hook: () => void): void {
        listen(script.fireHooks, hook, 'onFire');
      },
      onHit(hook: (hit: Hit) => void): void {
        listen(script.hitHooks, hook, 'onHit');
      },
      onKill(hook: (thing: ThingHandle) => void): void {
        listen(script.killHooks, hook, 'onKill');
      },
      aim(): { thing: ThingHandle | null; at: [number, number, number]; distance: number } | null {
        const impact = arms.aimed(camera.camera, world(), camera.reach);
        return impact === null ? null : { thing: impact.entry === null ? null : handle(impact.entry), at: impact.at, distance: impact.distance };
      },
      get ammo(): number {
        return arms.ammo;
      },
      reload(): void {
        arms.reload();
      },
      burst(at: readonly [number, number, number], options: { color?: string; count?: number; speed?: number; size?: number } = {}): void {
        const { color = '#ffd35a', count = 20, speed = 4, size = 0.08 } = options;
        effects.burst(place(at), { color, count, speed, size });
      },
      mark(at: readonly [number, number, number], options: { color?: string; size?: number } = {}): void {
        const { color = '#a1060c', size = 1 } = options;
        effects.mark(place(at), [0, 1, 0], Math.min(20, Math.max(0.05, size)), color);
      },
      banner(text: unknown, seconds = 3): void {
        arms.banner(String(text).slice(0, 120), seconds);
      },
      restart,
      after(seconds: number, hook: () => void): () => void {
        return timer(seconds, hook, false);
      },
      every(seconds: number, hook: () => void): () => void {
        return timer(seconds, hook, true);
      },
      hud(text: unknown): void {
        script.hud = String(text).slice(0, 120);
        hud();
      },
      stat(name: string, value: string | number | null, options: { max?: number; color?: string } = {}): void {
        const shown = typeof value === 'number' ? Math.round(value * 100) / 100 : value;
        screen.stat(script.name, words(name, 24), shown === null ? null : { value: typeof shown === 'number' ? shown : words(shown, 40), ...options });
      },
      button(id: string, label: string | null, press?: () => void, options: { key?: string } = {}): void {
        if (label !== null && typeof press !== 'function') {
          throw new Error('A button takes an id, a label, and a function.');
        }
        screen.button(script.name, words(id, 24), label === null || press === undefined ? null : {
          label: words(label, 24),
          key: options.key ?? null,
          press: () => {
            run(press);
          },
        });
      },
      dialog(title: string, text = '', choices: Record<string, () => void> = { OK: () => undefined }): void {
        const made = new Map(Object.entries(choices).map(([label, choose]) => [label.slice(0, 40), () => {
          run(choose);
        }]));
        screen.dialog(script.name, { title: words(title, 80), text: words(text, 400), choices: made });
      },
      win(text = '', options: EndWords = {}): void {
        arms.won = true;
        sounds.play('win');
        screen.end('won', ending('won', text, options), restart);
      },
      lose(text = '', options: EndWords = {}): void {
        sounds.play('down');
        screen.end('lost', ending('lost', text, options), restart);
      },
      meter(options: { type?: MeterKind; label?: string; zone?: [number, number]; speed?: number; seconds?: number }, done: (value: number, good: boolean) => void): void {
        if (typeof done !== 'function') {
          throw new Error('meter takes its options and a function.');
        }
        const { type = 'sweep', label = '', zone = [0.4, 0.6], speed = 1, seconds = 2.5 } = options;
        script.meterDone = done;
        screen.gauge(script.name, script.name, words(label, 60), new Meter({ kind: type, zone, speed, seconds }));
      },
      onTap(hook: (thing: ThingHandle | null, at: [number, number, number], on: OnPlane) => void): void {
        listen(script.tapHooks, hook, 'onTap');
      },
      onDrag(hook: (thing: ThingHandle, at: [number, number, number], onto: ThingHandle | null) => unknown): void {
        listen(script.dragHooks, hook, 'onDrag');
      },
      get pointer(): { at: [number, number, number] | null; thing: ThingHandle | null; down: boolean; on: OnPlane } {
        const now = pointer();
        const found = pick(now.at, null);
        return { at: [...found.at], thing: found.entry === null ? null : handle(found.entry), down: now.down, on: onPlane(now.at) };
      },
      camera: {
        get at(): [number, number, number] {
          const { x, y, z } = camera.camera.position;
          return [x, y, z];
        },
        get direction(): [number, number, number] {
          camera.camera.updateMatrixWorld();
          return ray([0.5, 0.5]).along;
        },
        look(target: ThingHandle | readonly [number, number, number], seconds?: number): void {
          const [x, y, z] = point(target, 0.6);
          camera.look(x, y, z, Number.isFinite(seconds) ? seconds : undefined);
        },
        shake(strength = 0.15, seconds = 0.4): void {
          if (!Number.isFinite(strength) || !Number.isFinite(seconds)) {
            throw new Error('shake takes a strength in meters and seconds.');
          }
          camera.shake(Math.min(3, Math.max(0, strength)), Math.min(10, Math.max(0, seconds)));
        },
      },
      path(from: Somewhere, to: Somewhere): [number, number, number][] {
        const width = typeof from === 'object' && 'id' in from ? (props.entries.get(from.id)?.thing.size[0] ?? 0.8) : 0.8;
        return nav.path(world(), point(from, 0), point(to, 0), Math.min(width, 1.2) / 2);
      },
      sees(from: Somewhere, to: Somewhere): boolean {
        return sees(world(), point(from, 0.8), point(to, 0.8));
      },
      onKey(hook: (code: string) => void): void {
        listen(script.keyHooks, hook, 'onKey');
      },
      held(code: string): boolean {
        return keys().has(code);
      },
      control(who: 1 | 2): { x: number; y: number; fire: boolean } {
        const down = keys();
        const [left, right, up, back, fire] = who === 2 ? ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Enter'] : ['KeyA', 'KeyD', 'KeyW', 'KeyS', 'Space'];
        const axis = (less: string, more: string): number => (down.has(more) ? 1 : 0) - (down.has(less) ? 1 : 0);
        return { x: axis(left, right), y: axis(back, up), fire: down.has(fire) };
      },
      onCollide(a: string, b: string, hook: (first: ThingHandle, second: ThingHandle | null) => void): void {
        if (typeof a !== 'string' || typeof b !== 'string' || typeof hook !== 'function') {
          throw new Error('onCollide takes two id prefixes and a function.');
        }
        script.collisions.push({ a, b, hook, met: new Set() });
      },
      random,
      shuffle<T>(list: readonly T[]): T[] {
        return list
          .map((item) => ({ item, order: random() }))
          .sort((a, b) => a.order - b.order)
          .map(({ item }) => item);
      },
      save: (key: string, value: unknown): void => {
        memory.set(words(key, 80), structuredClone(value));
        this.world.remember();
      },
      load(key: string, fallback: unknown = null): unknown {
        return memory.has(words(key, 80)) ? structuredClone(memory.get(words(key, 80))) : fallback;
      },
      solve(solver: () => SolveMove | null): void {
        if (typeof solver !== 'function') {
          throw new Error('solve takes a function.');
        }
        script.solver = solver;
      },
      file(name: string): ArrayBuffer | null {
        const bytes = props.file(name);
        return bytes === null ? null : bytes.slice(0);
      },
      sound: {
        play(name: string, options: { loop?: boolean; volume?: number } = {}): SoundHandle {
          return play(name, options.loop === true, options.volume ?? 1);
        },
        tone(frequency: number, seconds: number, volume = 0.3): void {
          tone(frequency, seconds, volume);
        },
        effect(name: Effect): void {
          sounds.play(name);
        },
      },
    };
  }

  /**
   * The audio context, made at the first sound and resumed at the next input where the browser
   * holds sound back until the player does something.
   *
   * @returns The context.
   */
  private context(): AudioContext {
    if (this.audio === null) {
      const audio = new AudioContext();
      this.audio = audio;
      const resume = (): void => {
        if (audio.state === 'suspended') {
          void audio.resume();
        }
      };
      for (const type of UNLOCK_EVENTS) {
        window.addEventListener(type, resume, { capture: true });
      }
    }
    if (this.audio.state === 'suspended') {
      void this.audio.resume().catch(() => undefined);
    }
    return this.audio;
  }

  /**
   * Plays an audio file for a script.
   *
   * @param script The script.
   * @param name The file's name.
   * @param loop Whether it loops.
   * @param volume Its volume, from 0 to 1.
   * @returns A handle that stops it.
   * @throws An `Error` where the game has no such file.
   */
  private play(script: Running, name: string, loop: boolean, volume: number): SoundHandle {
    const bytes = this.world.props.file(name);
    if (bytes === null) {
      throw new Error(`The game has no file "${name}".`);
    }
    if (this.world.sounds.muted) {
      return { playing: false, stop: () => undefined };
    }
    const audio = this.context();
    const key = `${name}:${bytes.byteLength}`;
    let buffer = this.decoded.get(key);
    if (buffer === undefined) {
      buffer = audio.decodeAudioData(bytes.slice(0));
      this.decoded.set(key, buffer);
    }
    const gain = audio.createGain();
    gain.gain.value = Math.min(1, Math.max(0, Number.isFinite(volume) ? volume : 1));
    gain.connect(audio.destination);
    let source: AudioBufferSourceNode | null = null;
    let playing = false;
    let stopped = false;
    const sound = {
      stop: (): void => {
        stopped = true;
        playing = false;
        source?.stop();
        gain.disconnect();
        script.sounds.delete(sound);
      },
    };
    script.sounds.add(sound);
    buffer.then(
      (decoded) => {
        if (stopped || script.stopped) {
          return;
        }
        source = audio.createBufferSource();
        source.buffer = decoded;
        source.loop = loop;
        source.connect(gain);
        source.onended = () => {
          playing = false;
          // A sound that ends by itself lets go of its nodes, so one played on every touch does not pile up.
          gain.disconnect();
          script.sounds.delete(sound);
        };
        source.start();
        playing = true;
      },
      () => {
        this.decoded.delete(key);
        if (!script.stopped) {
          this.stopWith(script, `The sound "${name}" could not be read.`, null);
        }
      },
    );
    return {
      get playing(): boolean {
        return playing;
      },
      stop: sound.stop,
    };
  }

  /**
   * Plays a short tone for a script, a soft-edged sine.
   *
   * @param script The script.
   * @param frequency The pitch in hertz.
   * @param seconds How long it sounds.
   * @param volume Its volume, from 0 to 1.
   */
  private tone(script: Running, frequency: number, seconds: number, volume: number): void {
    if (![frequency, seconds, volume].every(Number.isFinite)) {
      throw new Error('A tone takes a frequency, seconds, and a volume.');
    }
    if (this.world.sounds.muted) {
      return;
    }
    const audio = this.context();
    const oscillator = audio.createOscillator();
    const gain = audio.createGain();
    const length = Math.min(5, Math.max(0.02, seconds));
    const start = audio.currentTime;
    oscillator.frequency.value = Math.min(20000, Math.max(20, frequency));
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(Math.min(1, Math.max(0, volume)), start + 0.01);
    gain.gain.linearRampToValueAtTime(0, start + length);
    oscillator.connect(gain).connect(audio.destination);
    const sound = {
      stop: (): void => {
        oscillator.stop();
        gain.disconnect();
      },
    };
    script.sounds.add(sound);
    oscillator.onended = () => {
      gain.disconnect();
      script.sounds.delete(sound);
    };
    oscillator.start(start);
    oscillator.stop(start + length);
  }
}
