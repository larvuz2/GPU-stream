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
import type { Effects } from './effects';
import type { Life } from './life';
import { UNLOCK_EVENTS, type Sounds, type Effect } from './sounds';
import type { World } from './world';
import type { Entry, Props } from './props';
import { footprintRadius, type Simulation } from './sim';
import { changedFields, columnOf, FLOOR_TOP, isLit, LIMITS, readThing, SCRIPT_LIMITS, type Thing, nameOf } from './things';

/** The global name a running script's wrapper hands itself to, for the moment it runs. */
export const SCRIPT_GATE = '__moodyGameScript';
/** How a script's code is named in stacks: its token follows. */
const SOURCE_PREFIX = 'moody-script-';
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
}

/** The player, as a script sees it. */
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
  /** Sound through Web Audio. */
  readonly sound: {
    /** Plays an audio file of the game's, once or looping, at a volume from 0 to 1. */
    play(name: string, options?: { loop?: boolean; volume?: number }): SoundHandle;
    /** Plays a short tone. */
    tone(frequency: number, seconds: number, volume?: number): void;
    /** Plays one of the game's own sounds: `hit`, `down`, `win`, `bite`, `reload`, or an action's. */
    effect(name: Effect): void;
  };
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
  /** The world's solid shape now. */
  world(): World;
  /** Starts the game over. */
  restart(): void;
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
        hook({ thing: this.handle(entry), at: [...at], distance, damage });
      }
    });
  }

  /** Tells the scripts something was brought down. */
  emitDown(entry: Entry): void {
    this.emit((script) => {
      for (const hook of script.killHooks) {
        hook(this.handle(entry));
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
    this.touch();
    this.renderHud();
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
      if (entry.hidden || entry.thing.shape === 'light') {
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
      for (const script of this.running) {
        if (script.stopped || entry.removed) {
          continue;
        }
        try {
          for (const hook of script.touchHooks) {
            hook(this.handle(entry));
          }
        } catch (error) {
          this.fail(script, error);
        }
      }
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
  private handle(entry: Entry): ThingHandle {
    const { props } = this.world;
    const time = (): number => this.world.time();
    const read = (fields: Record<string, unknown>): Thing => this.read(fields, entry);
    const hurt = (damage: number): void => {
      if (this.world.life.hurt(entry, damage, [0, 0])) {
        this.world.arms.fallen += 1;
        this.world.sounds.play('down');
        this.emitDown(entry);
      }
    };
    return {
      id: entry.thing.id,
      name: nameOf(entry.thing),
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
        const next = read(changedFields(entry.thing, fields));
        props.change(entry, next);
      },
      remove(): void {
        if (!entry.removed) {
          props.remove(entry);
        }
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
    const first = problems[0];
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
    const { props, sim, arms, effects, sounds, camera } = this.world;
    const world = (): World => this.world.world();
    const restart = (): void => {
      // After the frame that asked: restarting takes every script down, the one asking included.
      queueMicrotask(() => {
        this.world.restart();
      });
    };
    const place = (at: readonly number[]): Vector => {
      const [x, y, z] = at;
      if (at.length !== 3 || !Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) {
        throw new Error('A place is three numbers: [x, y, z].');
      }
      return [x ?? 0, y ?? 0, z ?? 0];
    };
    const listen = <T>(list: T[], hook: T, name: string): void => {
      if (typeof hook !== 'function') {
        throw new Error(`${name} takes a function.`);
      }
      list.push(hook);
    };
    const time = (): number => this.world.time();
    const height = (): number => this.world.height();
    const handle = (entry: Entry): ThingHandle => this.handle(entry);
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
        const thing = read({ shape: 'box', ...fields, id });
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
