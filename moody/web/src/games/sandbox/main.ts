/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Three.js game's program: the playground every Three.js project starts with, run in the
 * game frame (`bridge.ts`) as one classic script.
 *
 * At its start it builds its own page inside the frame's empty document (the canvas, the touch
 * controls, a one-line hint of the controls that fades at the first input, and the scripts' line
 * of text at the top), draws the base world and the stand-in at once, and says `ready`. From then
 * on it answers the studio's messages, read through `toStudioMessage` and taken only from the
 * frame's parent: `play` (the game starts over, plays itself through given steps at once, and
 * starts over again, `playtest` below), `apply` (the character, the tuning knobs, the world, and the scripts; one at a
 * time, in order, each answered by `applied` once every model and picture it names has loaded or
 * failed and its new scripts have run a frame, so a script that fails at once is in its
 * `problems`), `screenshot` (a PNG of the frame as it is drawn now), `state`, and `pause`. A failure nobody asked about is posted as
 * `error`; where WebGL cannot start, the page says so in a sentence, posts `error` and `ready`,
 * and answers each request with the stand-in and no picture, so the studio is never left waiting.
 *
 * A new world is applied in place (`props.ts`, `scene.ts`): the player keeps its place and only
 * what changed is rebuilt. The simulation's world is made again from the things whenever a solid
 * thing changed or moved, and a player standing on a thing that moved is carried with it.
 *
 * A game whose play names an action (`action.ts`) is aimed and fired with the camera in the
 * player's eyes or over its shoulder, and its creatures live by `life.ts`. A new round (after a
 * win) puts the world back as the last manifest gave it and the player back at the start, then
 * restarts the scripts.
 *
 * A playtest runs the same step the loop runs, at a fixed rate and without waiting for frames, so
 * it works while the game is paused or its tab is behind: the steps hold the stick, the buttons,
 * and the aim; sound is off; the picture handed back is the last hit's, or the end's. Aiming at a target, it leads one that runs from a
 * shot that flies and steps aside from scenery that covers it, as a player would.
 *
 * The loop keeps the simulation (`sim.ts`) apart from drawing. Each frame it reads the controls
 * once, runs the scripts' hooks and the things' motion, turns the stick into a world direction by
 * the camera's yaw, hands that and the button presses to the simulation through its named inputs,
 * and advances it in fixed steps from an
 * accumulator, which is capped so that a stalled tab drops time instead of racing to catch up.
 * It then draws the player between its last two steps (by the accumulator's remainder), so motion
 * is smooth at any refresh rate. Nothing on that path reads page layout (the screen's size is read
 * when it changes), and in a world where nothing moves and no script runs, nothing on it allocates.
 *
 * Drawing is kept light enough for a phone: the pixel ratio is capped (lower on a touch screen),
 * antialiasing is on only where the pixels are coarse enough to need it, the world's shadow map
 * is drawn only when something in it changed or moves, and the character's shadow is a blob.
 * @module
 */
import { STARTED } from './clock';
import game from '../../../../game.json' with { type: 'json' };
import { Fog, Mesh, MeshLambertMaterial, SpotLight, Vector3, WebGLRenderer } from 'three';
import {
  toStudioMessage,
  type ApplyMessage,
  type GameMessage,
  type GameProblem,
  type GameState,
  type PlayFacts,
  type PlayStep,
  type Target3,
} from '../bridge';
import { Arms, type Trigger } from './action';
import { OrbitCamera } from './camera';
import { Angler } from './angler';
import { Effects } from './effects';
import { Life } from './life';
import { Nav, walkable } from './nav';
import { Sounds, UNLOCK_EVENTS } from './sounds';
import { Cast, type Settled } from './cast';
import type { Motion } from './figure';
import { Controls } from './input';
import { Motions } from './motion';
import { Pointer, type PointerAct, type Spot } from './pointer';
import { Props, type Entry } from './props';
import { addBlob, applyLook, buildStage, placeBlob, readable, reflectSky } from './scene';
import { sceneryGeometry } from './scenery';
import { ScriptHost, type Picked, type SolveMove } from './scripts';
import { footprintRadius, Simulation, STEP } from './sim';
import { supportHeight } from './world';
import { columnOf, FLOOR_TOP, readPlay, readWorld, seeded, solidWorld, BEASTS, VEHICLES, type KitWords, type Play } from './things';
import { Creature } from './creatures';
import { DEFAULTS, resolveTuning } from './tuning';
import { bottomBar, Screen, topBar, UI_STYLE } from './ui';

/** The most time the loop catches up in one frame, in seconds; more is dropped rather than raced through. */
const MAX_CATCH_UP = 0.1;

/**
 * The page's own styles: the canvas filling the frame, the hint, and the touch controls, kept clear
 * of a phone's notch. The hint sits at the bottom, since the studio draws over the frame's top left,
 * in the stack the scripts' buttons share (`ui.ts`), which ends left of the touch buttons.
 */
const STYLE = `
html, body { margin: 0; height: 100%; overflow: hidden; background: #1c1f24; touch-action: none;
  -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent; }
canvas.game { position: fixed; inset: 0; width: 100%; height: 100%; display: block; outline: none; }
.hint { order: 3; box-sizing: border-box; padding: 7px 14px; border-radius: 16px;
  background: rgba(24, 28, 34, 0.55); color: #fff; font: 500 13px/1.35 system-ui, -apple-system, 'Segoe UI', sans-serif;
  text-align: center; pointer-events: none; transition: opacity 0.8s ease; }
.hint.gone { opacity: 0; }
.notice { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center; padding: 24px;
  color: #e6e8eb; font: 15px/1.5 system-ui, -apple-system, 'Segoe UI', sans-serif; text-align: center; }
.touch { display: none; }
.touch.on { display: block; }
.stick { position: fixed; left: -60px; top: -60px; width: 120px; height: 120px; border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.6); background: rgba(24, 28, 34, 0.18); box-sizing: border-box;
  opacity: 0; pointer-events: none; transition: opacity 0.12s; }
.stick.on { opacity: 1; }
.knob { position: absolute; left: 32px; top: 32px; width: 52px; height: 52px; border-radius: 50%;
  background: rgba(255, 255, 255, 0.85); }
.pad { position: fixed; display: flex; align-items: center; justify-content: center; border-radius: 50%;
  box-sizing: border-box; border: 2px solid rgba(255, 255, 255, 0.65); background: rgba(24, 28, 34, 0.3);
  color: #fff; font: 600 13px system-ui, -apple-system, 'Segoe UI', sans-serif; touch-action: none; }
.pad.down { background: rgba(255, 255, 255, 0.4); }
.pad.jump { width: 80px; height: 80px; right: calc(env(safe-area-inset-right) + 20px); bottom: calc(env(safe-area-inset-bottom) + 28px); }
.pad.dash { width: 60px; height: 60px; right: calc(env(safe-area-inset-right) + 112px); bottom: calc(env(safe-area-inset-bottom) + 76px); }
.hud { order: 3; margin-left: auto; max-width: 100%; box-sizing: border-box; padding: 6px 12px; border-radius: 12px; display: none;
  background: rgba(24, 28, 34, 0.55); color: #fff; font: 600 14px/1.4 system-ui, -apple-system, 'Segoe UI', sans-serif;
  text-align: right; white-space: pre-line; pointer-events: none; font-variant-numeric: tabular-nums; }
.hud.on { display: block; }
.pad[hidden] { display: none; }
.pad.fire { width: 92px; height: 92px; right: calc(env(safe-area-inset-right) + 18px); bottom: calc(env(safe-area-inset-bottom) + 24px);
  background: rgba(190, 40, 30, 0.55); font-size: 15px; }
.pad.zoom { width: 58px; height: 58px; right: calc(env(safe-area-inset-right) + 22px); bottom: calc(env(safe-area-inset-bottom) + 128px); }
.armed .pad.jump { width: 62px; height: 62px; right: calc(env(safe-area-inset-right) + 122px); bottom: calc(env(safe-area-inset-bottom) + 22px); }
.armed .pad.dash { width: 52px; height: 52px; right: calc(env(safe-area-inset-right) + 112px); bottom: calc(env(safe-area-inset-bottom) + 96px); }
.crosshair { position: fixed; left: 50%; top: 50%; width: 32px; height: 32px; margin: -16px 0 0 -16px; display: none; pointer-events: none;
  background:
    linear-gradient(#fff, #fff) 50% 0 / 3px 10px no-repeat, linear-gradient(#fff, #fff) 50% 100% / 3px 10px no-repeat,
    linear-gradient(#fff, #fff) 0 50% / 10px 3px no-repeat, linear-gradient(#fff, #fff) 100% 50% / 10px 3px no-repeat,
    radial-gradient(circle, #fff 0 2px, transparent 2.5px);
  filter: drop-shadow(0 0 1px #000) drop-shadow(0 0 2px rgba(0, 0, 0, 0.8)); }
.crosshair.on { display: block; }
.crosshair.over { filter: brightness(0.6) sepia(1) saturate(30) hue-rotate(-50deg) drop-shadow(0 0 2px #000); }
.crosshair.hit { transform: rotate(45deg) scale(1.35); }
.crosshair.frame { width: 44vmin; height: 30vmin; margin: -15vmin 0 0 -22vmin; background: none; border: 2px solid rgba(255, 255, 255, 0.85); border-radius: 8px; }
.ammo, .score { color: #fff; pointer-events: none; font: 700 18px/1.3 system-ui, -apple-system, 'Segoe UI', sans-serif;
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.85); font-variant-numeric: tabular-nums; }
.ammo { position: fixed; right: calc(env(safe-area-inset-right) + 18px); bottom: calc(env(safe-area-inset-bottom) + 18px); font-size: 24px; }
.touch.on.armed ~ .ammo { bottom: calc(env(safe-area-inset-bottom) + 200px); }
.score { order: 2; white-space: nowrap; }
@media (max-height: 280px) { .hint { display: none; } }
.hint[hidden] { display: none; }
.banner { position: fixed; left: 50%; top: 26%; transform: translate(-50%, -50%); width: max-content; max-width: 88%; display: none; color: #fff;
  text-align: center; white-space: pre-line; pointer-events: none; font: 800 30px/1.3 system-ui, -apple-system, 'Segoe UI', sans-serif;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.9); }
.banner.on { display: block; }
.veil { position: fixed; inset: 0; pointer-events: none; }
.veil.shot { animation: shot 0.3s ease-out; }
@keyframes shot { 0% { background: rgba(255, 255, 255, 0.9); } 100% { background: rgba(255, 255, 255, 0); } }
`;

/**
 * Posts a message to the studio.
 *
 * @param message The message.
 * @param transfer Buffers handed over rather than copied.
 */
function post(message: GameMessage, transfer: Transferable[] = []): void {
  window.parent.postMessage(message, '*', transfer);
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
 * Claims a page error for the script it came from, which reports it as one of its problems.
 *
 * @param error What was thrown, where the page has it.
 * @param message The page's message.
 * @param file The page's file name for it.
 * @param line The page's line for it.
 * @returns `true` where a script took it.
 */
type Claim = (error: unknown, message: string, file: string, line: number) => boolean;

/**
 * Posts failures nobody asked about to the studio, except a script's, which the scripts report.
 *
 * @returns A function that sets who may claim a failure first.
 */
function reportFailures(): (claim: Claim) => void {
  let claim: Claim = () => false;
  window.addEventListener('error', (event) => {
    if (claim(event.error, event.message, event.filename, event.lineno)) {
      event.preventDefault();
      return;
    }
    post({ moodyGame: 'error', message: event.message || 'The game stopped with an error.' });
  });
  window.addEventListener('unhandledrejection', (event) => {
    if (claim(event.reason, describe(event.reason), '', 0)) {
      event.preventDefault();
      return;
    }
    post({ moodyGame: 'error', message: describe(event.reason) });
  });
  return (next) => {
    claim = next;
  };
}

/**
 * Puts the page's styles into the document.
 *
 * @returns The canvas to draw on.
 */
function buildPage(): HTMLCanvasElement {
  const style = document.createElement('style');
  style.textContent = STYLE + UI_STYLE;
  document.head.append(style);
  const canvas = document.createElement('canvas');
  canvas.className = 'game';
  canvas.tabIndex = 0;
  document.body.append(canvas);
  return canvas;
}

/**
 * Answers the studio where WebGL cannot start: a sentence on the page, `error` and then `ready`,
 * and an answer to every request after it, so that nothing waits.
 *
 * @param canvas The canvas that could not draw, taken away.
 */
function runWithoutGraphics(canvas: HTMLCanvasElement): void {
  canvas.remove();
  const notice = document.createElement('div');
  notice.className = 'notice';
  notice.textContent = 'This game needs 3D graphics, which this browser could not start.';
  document.body.append(notice);
  const message = 'WebGL could not start in this browser.';
  post({ moodyGame: 'error', message });
  let paused = false;
  // The studio sends nothing before `ready`, so the answers below are reached only through it.
  post({ moodyGame: 'ready', ms: Math.round(performance.now() - STARTED) });
  window.addEventListener('message', (event) => {
    if (event.source !== window.parent) {
      return;
    }
    const request = toStudioMessage(event.data);
    if (request === null) {
      return;
    }
    switch (request.moodyGame) {
      case 'apply':
        post({ moodyGame: 'applied', rev: request.rev, tier: 'stand-in', clips: [], error: message, problems: [] });
        break;
      case 'screenshot':
        post({ moodyGame: 'screenshot', id: request.id, png: null });
        break;
      case 'play':
        post({ moodyGame: 'played', id: request.id, facts: null, png: null });
        break;
      case 'state':
        post({
          moodyGame: 'state',
          id: request.id,
          state: {
            tier: 'stand-in',
            clips: [],
            position: [0, 0, 0],
            facing: [0, 0, 1],
            speed: 0,
            grounded: true,
            fps: 0,
            paused,
            things: 0,
            scripts: [],
            problems: [],
            hud: [],
          },
        });
        break;
      case 'pause':
        paused = request.paused;
        break;
    }
  });
}

/** The rate a playtest steps at, in steps a second. */
const PLAY_RATE = 30;
/** The longest a playtest runs, in seconds of game time. */
const PLAY_SECONDS = 90;
/** How near a playtest walks to what it aims at, in meters. */
const PLAY_NEAR = 12;
/** How near a playtest's `to` counts as there, in meters, on foot and in a vehicle. */
const ARRIVED = 1.2;
/** A torch's strength, how far it reaches in meters, and half its beam's angle. */
const TORCH_STRENGTH = 14;
const TORCH_REACH = 24;
const TORCH_ANGLE = 0.5;
const DRIVEN_PAST = 5;
/** How near a thing a step's `when` watches for must come to `at`, in meters. */
const WHEN_NEAR = 0.8;

/**
 * Shows the controls' hint until the first input.
 *
 * @param touch Whether the screen is a touch screen.
 * @returns A function that fades the hint away.
 */
function showHint(touch: boolean): { fade: () => void; arm: (armed: boolean, kit: KitWords, own?: string, shown?: boolean) => void } {
  const hint = document.createElement('div');
  hint.className = 'hint';
  const arm = (armed: boolean, kit: KitWords, own = '', shown = true): void => {
    const built = touch ? (armed ? kit.moveAim : kit.moveLook) : armed ? kit.shoot : kit.walk;
    hint.textContent = own || built;
    hint.hidden = !shown;
  };
  bottomBar().append(hint);
  // Faded, it keeps its room, so the view does not jump as the first input lands.
  const fade = (): void => {
    hint.classList.add('gone');
  };
  return { fade, arm };
}

/**
 * The controls' hint for a game played otherwise than on foot.
 *
 * @param play The game's settings.
 * @param touch Whether the screen is a touch screen.
 * @returns The hint, or `''` for the usual one.
 */
function hintFor(play: Play, touch: boolean): string {
  const { kit } = play;
  switch (play.move) {
    case 'none':
      return play.action === 'cast' ? (touch ? kit.castTouch : kit.castMouse) : touch ? kit.tap : kit.click;
    case 'drive':
      return touch ? kit.driveTouch : kit.drive;
    case 'lanes':
      return touch ? kit.lanesTouch : kit.lanes;
    case 'grid':
      return touch ? kit.gridTouch : kit.grid;
    case 'fly':
      return touch ? kit.flyTouch : kit.fly;
    default:
      return play.view === 'side' ? (touch ? kit.sideTouch : kit.side) : '';
  }
}

/**
 * Puts the scripts' line of text on the page.
 *
 * @returns Its element.
 */
function buildHud(): HTMLElement {
  const hud = document.createElement('div');
  hud.className = 'hud';
  hud.setAttribute('role', 'status');
  topBar().append(hud);
  return hud;
}

/**
 * Waits for the loop to draw a couple of frames, or a moment where it draws none (a paused game).
 *
 * @returns A promise that settles then.
 */
function afterFrames(): Promise<void> {
  return new Promise((resolve) => {
    const limit = window.setTimeout(resolve, 250);
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        // The loop's own frame callback ran before this one, so the scripts have had their frame.
        window.clearTimeout(limit);
        resolve();
      });
    });
  });
}

/** Starts the game. */
function start(): void {
  const setClaim = reportFailures();
  const canvas = buildPage();
  const lite = window.matchMedia('(pointer: coarse)').matches;
  const pixelRatio = (): number => Math.min(window.devicePixelRatio || 1, lite ? 1.5 : 2);
  let renderer: WebGLRenderer;
  try {
    renderer = new WebGLRenderer({ canvas, antialias: !lite && pixelRatio() < 1.5, powerPreference: 'high-performance' });
  } catch {
    runWithoutGraphics(canvas);
    return;
  }
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  const anisotropy = Math.min(lite ? 4 : 8, renderer.capabilities.getMaxAnisotropy());

  let tuning = DEFAULTS;
  /** The knobs the last `apply` set, which say whether the character's height was asked for. */
  let asked: Readonly<Record<string, number>> = {};
  const base = readWorld(null);
  const stage = buildStage(base.look, lite, anisotropy);
  const props = new Props(stage, lite, anisotropy);
  // Its boxes are drawn before the first await, so what follows finds them.
  void props.applyWorld(base.things);
  addBlob(stage);
  let world = solidWorld(stage.look, base.things);
  const view = new OrbitCamera(1);
  const sim = new Simulation(world, tuning);
  const cast = new Cast(renderer, stage.scene, view.camera, lite, anisotropy);
  const hint = showHint(lite);
  const controls = new Controls(canvas, hint.fade);
  const sounds = new Sounds();
  const effects = new Effects(stage.scene, lite);
  const nav = new Nav();
  const life = new Life(props, nav);
  stage.scene.add(view.camera);
  /** The flashlight a game's play gives the player: it casts no shadows, so it costs one light. */
  const torch = new SpotLight('#fff2d8', TORCH_STRENGTH, TORCH_REACH, TORCH_ANGLE, 0.6, 1);
  for (const type of UNLOCK_EVENTS) {
    window.addEventListener(type, () => {
      sounds.unlock();
    }, { capture: true });
  }
  /** Seconds of game time, which stands still while the game is paused. */
  let time = 0;
  /** How many hits there have been, which tells a playtest when to take its picture. */
  let strikes = 0;
  /** How far the last hit was, so a playtest's picture is of the nearest one. */
  let struckAt = 0;
  const screen = new Screen();
  const pointer = new Pointer(canvas);
  const motions = new Motions(props, () => time);
  /** Whether a playtest is under way. */
  let playing = false;
  /** The chance scripts draw from: a playtest's is the same every time. */
  let random = Math.random;
  /** What the scripts keep between visits. */
  const memory = new Map<string, unknown>();
  const arms = new Arms(stage.scene, props, effects, sounds, life, {
    fired: () => {
      scripts.emitFire();
    },
    hit: (entry, at, distance, damage) => {
      strikes += 1;
      struckAt = distance;
      scripts.emitHit(entry, at, distance, damage);
    },
    down: (entry) => {
      scripts.emitDown(entry);
    },
    again: () => {
      restart();
    },
  });
  const scripts = new ScriptHost({
    props,
    sim,
    height: () => tuning.height,
    time: () => time,
    hud: buildHud(),
    arms,
    effects,
    sounds,
    life,
    camera: view,
    world: () => world,
    restart: () => {
      restart();
    },
    screen,
    motions,
    pick: (spot, past) => pick(spot, past),
    ray: (spot) => ray(spot),
    nav,
    pointer: () => ({ at: pointer.at, down: pointer.down }),
    keys: () => controls.down,
    random: () => random(),
    memory,
    remember: () => {
      if (playing) {
        return;
      }
      post({ moodyGame: 'save', saved: Object.fromEntries(memory) });
    },
  });
  const angler = new Angler(stage.scene, props, arms, screen, sounds, effects);
  window.addEventListener('keydown', (event) => {
    if (!event.repeat) {
      screen.key(event.code);
      scripts.emitKey(event.code);
    }
  });

  /**
   * What lies under a place on screen: the nearest thing, else the ground, else the level plane the
   * game is played in (the upright one through the start, seen side on).
   *
   * @param spot The place, as fractions of the screen.
   * @param past A thing looked through.
   * @returns The thing, if any, and the point.
   */
  const ray = (spot: Spot): { from: [number, number, number]; along: [number, number, number] } => {
    view.camera.updateMatrixWorld();
    const from = view.camera.position;
    const along = new Vector3(spot[0] * 2 - 1, 1 - spot[1] * 2, 0.5).unproject(view.camera).sub(from).normalize();
    return { from: [from.x, from.y, from.z], along: [along.x, along.y, along.z] };
  };

  const pick = (spot: Spot, past: Entry | null): Picked => {
    const {
      from: [fx, fy, fz],
      along: [ax, ay, az],
    } = ray(spot);
    const from = new Vector3(fx, fy, fz);
    const along = new Vector3(ax, ay, az);
    const impact = arms.cast([from.x, from.y, from.z], [along.x, along.y, along.z], 2000, world, past, true);
    const side = arms.play.view === 'side';
    if (impact !== null && (impact.entry !== null || !side)) {
      return { entry: impact.entry, at: impact.at };
    }
    const [sx, sz] = world.spawn;
    const reach = side ? (sz - from.z) / along.z : -from.y / along.y;
    const distance = Number.isFinite(reach) && reach > 0 ? reach : 40;
    const at: [number, number, number] = [from.x + along.x * distance, from.y + along.y * distance, from.z + along.z * distance];
    return { entry: null, at: side ? at : [at[0] || sx, at[1], at[2]] };
  };

  /**
   * The level direction of the action in a flat view: toward the pointer where one is used, else the
   * way the player faces.
   */
  const aimLine = (): void => {
    const flat = view.perspective === 'flat';
    if (!flat || !arms.armed) {
      arms.line = null;
      return;
    }
    const side = arms.play.view === 'side';
    // Seen flat, shots skim the ground, where the things they are meant for stand.
    const height = sim.y + Math.min(0.45, tuning.height * 0.3);
    let along: [number, number, number] = [Math.sin(sim.yaw), 0, Math.cos(sim.yaw)];
    if (pointer.seen && arms.play.move !== 'fly') {
      const { at } = pick(pointer.at, null);
      const to: [number, number, number] = [at[0] - sim.x, side ? at[1] - height : 0, side ? 0 : at[2] - sim.z];
      const length = Math.hypot(...to);
      if (length > 0.2) {
        along = [to[0] / length, to[1] / length, to[2] / length];
      }
    }
    arms.line = { from: [sim.x, height, sim.z], along };
  };

  /** What the player rides in place of the figure, as its play asks: a vehicle, or an animal that walks. */
  let ride: Mesh | null = null;
  let beast: Creature | null = null;
  /** How tall the animal's species is built, in meters. */
  let beastHeight = 1;
  let riding = '';
  const mount = (play: Play): void => {
    const key = `${play.ride} ${play.rideColor ?? ''}`;
    if (key === riding) {
      return;
    }
    riding = key;
    if (ride !== null) {
      stage.scene.remove(ride);
      ride.geometry.dispose();
      ride = null;
    }
    if (beast !== null) {
      stage.scene.remove(beast.object);
      beast.dispose();
      beast = null;
    }
    const animal = BEASTS.find((one) => one === play.ride);
    const vehicle = VEHICLES.find((one) => one === play.ride);
    if (animal !== undefined) {
      beast = new Creature(animal, play.rideColor);
      beastHeight = game.world.natural.species[animal].size[1] ?? 1;
      stage.scene.add(beast.object);
    } else if (vehicle !== undefined) {
      ride = new Mesh(sceneryGeometry(vehicle, play.rideColor), new MeshLambertMaterial({ vertexColors: true, flatShading: true }));
      ride.castShadow = false;
      stage.scene.add(ride);
    }
  };

  setClaim((error, message, file, line) => scripts.claim(error, message, file, line));
  /** The lights the reflected sky was last made with. */
  let reflected = '';
  /** What the last `apply` could not do as asked, beside what the scripts report. */
  let worldProblems: GameProblem[] = [];
  /** Where each solid thing stood when the simulation's world was last made, to carry the player with it. */
  const solidPlaces = new Map<Entry, [number, number, number]>();

  /** Makes the simulation's world again from the things where they are now. */
  const rebuildWorld = (): void => {
    const shown = [...props.entries.values()].filter((entry) => !entry.hidden);
    const places = new Map(shown.map((entry) => [entry.thing, props.placeOf(entry)]));
    world = solidWorld(stage.look, shown.map((entry) => entry.thing), (thing) => places.get(thing) ?? thing.at);
    sim.setWorld(world);
    solidPlaces.clear();
    for (const entry of shown) {
      solidPlaces.set(entry, props.placeOf(entry));
    }
  };

  /**
   * Carries a grounded player with the solid thing it stands on, by how far the thing moved since
   * the simulation's world was last made.
   */
  const carryPlayer = (): void => {
    if (!sim.grounded) {
      return;
    }
    const r = footprintRadius(tuning.height);
    for (const [entry, before] of solidPlaces) {
      if (entry.removed || !entry.thing.solid || entry.thing.shape === 'ramp') {
        continue;
      }
      const now = props.placeOf(entry);
      const dx = now[0] - before[0];
      const dy = now[1] - before[1];
      const dz = now[2] - before[2];
      if (dx === 0 && dy === 0 && dz === 0) {
        continue;
      }
      const box = columnOf(entry.thing, before[0], before[1], before[2], FLOOR_TOP);
      const standing = Math.abs(sim.y - box.top) < 1e-3;
      const over = sim.x + r > box.x0 && sim.x - r < box.x1 && sim.z + r > box.z0 && sim.z - r < box.z1;
      if (standing && over) {
        sim.carry(dx, dy, dz);
        return;
      }
    }
  };

  /** Whether the round has yet to run its first frame, after which the scenery is cleared again. */
  let unsettled = true;

  /** Clears scattered scenery from under what stands as a round begins. */
  const settle = (): void => {
    if (props.clearScatter()) {
      rebuildWorld();
    }
  };

  /** Sets the knobs: a player who is an animal stands as `world.beastHeight` unless a height was asked. */
  const stature = (beast: boolean): void => {
    const knobs = resolveTuning(asked);
    tuning = beast && asked.height === undefined ? { ...knobs, height: game.world.beastHeight } : knobs;
    sim.setTuning(tuning);
  };

  /** Takes the world's play settings: the camera's seat, what is in hand, and the controls. */
  const takePlay = (given: Record<string, unknown>): void => {
    arms.setPlay(readPlay(given));
    const { play } = arms;
    const flat = play.view === 'top' || play.view === 'side' || play.view === 'fixed';
    if (play.view === 'top' || play.view === 'side' || play.view === 'fixed') {
      view.lay({ span: play.span, angle: play.angle, center: play.center, follows: play.view !== 'fixed' && play.move !== 'none' });
    } else {
      view.sit(play.view === 'auto' ? (arms.armed ? 'shoulder' : 'third') : play.view);
    }
    sim.setMotion({
      mode: play.move,
      pace: play.pace,
      lanes: play.lanes,
      cell: play.cell,
      bounds: play.bounds,
      side: play.view === 'side',
      ahead: flat ? -1 : 1,
    });
    stature(BEASTS.some((one) => one === play.ride));
    mount(play);
    // Added only when asked for: a light more is every material's shader compiled anew.
    if (play.torch) {
      stage.scene.add(torch, torch.target);
    } else {
      stage.scene.remove(torch, torch.target);
    }
    controls.arm(arms.armed, play.zoom > 1 && !flat);
    const onFoot = play.move === 'walk';
    controls.shape(play.move !== 'none', flat, onFoot || play.move === 'lanes' || (play.move === 'fly' && !flat), onFoot || (play.move === 'fly' && !flat));
    controls.label(play.words);
    hint.arm(arms.armed, play.kit, play.words.hintText || hintFor(play, lite), play.hint);
    cast.dress(play.person);
    for (const one of [cast.body, ride, beast?.object]) {
      if (one) {
        readable(one);
      }
    }
    holdModel();
  };

  /** Puts what is held in the camera's frame from the eyes, else on the character. */
  const holdModel = (): void => {
    const holder = view.perspective === 'first' ? view.camera : cast.body;
    if (arms.model.parent !== holder) {
      holder.add(arms.model);
    }
  };

  /**
   * Starts a new round: the world stands as the last manifest gave it and the player is back at the
   * start before the scripts start over, so what a script does as it loads holds in every round.
   */
  const restart = (): void => {
    screen.reset();
    motions.clear();
    angler.reset();
    pointer.clear();
    effects.clear();
    arms.reset();
    arms.banner('');
    view.settle();
    scripts.restart(() => {
      life.revive();
      rebuildWorld();
      sim.restart();
    });
    life.prune();
    rebuildWorld();
    settle();
    unsettled = true;
    controls.clear();
  };

  canvas.addEventListener('webglcontextrestored', () => {
    renderer.shadowMap.needsUpdate = true;
  });

  const motion: Motion = {
    dt: 0,
    speed: 0,
    vy: 0,
    launchSpeed: 0,
    grounded: true,
    jumped: false,
    landed: false,
    landingSpeed: 0,
    dashing: false,
    walkSpeed: tuning.walkSpeed,
    runSpeed: tuning.runSpeed,
    height: tuning.height,
    yaw: 0,
    cameraYaw: 0,
    sideways: 0,
  };
  const turn: [number, number] = [0, 0];
  let seenJumps = 0;
  let seenLandings = 0;
  let seenRespawns = 0;
  let accumulator = 0;
  let last = performance.now();
  let paused = false;
  let frameRequest = 0;
  let pushedUp = false;
  let frames = 0;
  let fpsSince = last;
  let fps = 0;

  /**
   * Places everything for the current state and draws it.
   *
   * @param dt Seconds since the last frame, for the easing.
   */
  const draw = (dt: number): void => {
    const alpha = accumulator / STEP;
    const x = sim.prevX + (sim.x - sim.prevX) * alpha;
    const y = sim.prevY + (sim.y - sim.prevY) * alpha;
    const z = sim.prevZ + (sim.z - sim.prevZ) * alpha;
    const yaw = sim.prevYaw + (sim.yaw - sim.prevYaw) * alpha;
    if (sim.respawns !== seenRespawns) {
      seenRespawns = sim.respawns;
      view.snap();
    }
    view.zoom(arms.zoomed);
    view.update(dt, x, y, z, tuning, world);
    const first = view.perspective === 'first';
    const aiming = arms.armed && !first;
    props.faceCamera(view.camera.position.x, view.camera.position.z);
    if (stage.shadowsDirty) {
      stage.shadowsDirty = false;
      renderer.shadowMap.needsUpdate = true;
    }
    motion.dt = dt;
    motion.speed = sim.speed;
    motion.vy = sim.vy;
    motion.launchSpeed = sim.launchSpeed;
    motion.grounded = sim.grounded;
    motion.jumped = sim.jumps !== seenJumps;
    motion.landed = sim.landings !== seenLandings;
    motion.landingSpeed = sim.landingSpeed;
    motion.dashing = sim.dashing;
    motion.walkSpeed = tuning.walkSpeed;
    motion.runSpeed = tuning.runSpeed;
    motion.height = tuning.height;
    motion.yaw = aiming ? view.yaw : yaw;
    motion.cameraYaw = view.yaw;
    motion.sideways = -sim.vx * Math.cos(view.yaw) + sim.vz * Math.sin(view.yaw);
    seenJumps = sim.jumps;
    seenLandings = sim.landings;
    cast.body.position.set(x, y, z);
    // With an action over the shoulder, the character faces where the player aims.
    cast.body.rotation.y = aiming ? view.yaw : yaw;
    cast.body.scale.setScalar(tuning.height);
    if (torch.parent !== null) {
      // From the eyes it shines where the view looks; else from the chest, the way the player faces.
      const heading = aiming ? view.yaw : yaw;
      if (first) {
        torch.position.copy(view.camera.position);
        view.camera.getWorldDirection(torch.target.position).multiplyScalar(TORCH_REACH).add(torch.position);
      } else {
        torch.position.set(x + Math.sin(heading) * 0.35, y + tuning.height * 0.7, z + Math.cos(heading) * 0.35);
        torch.target.position.set(x + Math.sin(heading) * 6, y + 0.3, z + Math.cos(heading) * 6);
      }
    }
    const held = !first && arms.armed && cast.holds;
    arms.poseModel(view.camera, first, time, sim.speed, cast.holds);
    const [right, left] = held ? arms.grips() : [null, null];
    cast.hold(right, left);
    cast.update(motion);
    // A board or a lane seen flat with nobody walking it shows no figure standing in its middle.
    const bare = arms.play.move === 'none' && (arms.play.view === 'top' || arms.play.view === 'side' || arms.play.view === 'fixed');
    const figure = arms.play.ride === 'figure' && !bare && scripts.worn === 0;
    cast.body.visible = !first && figure;
    placeBlob(stage, world, x, y, z, tuning.height);
    stage.blob.visible &&= !first && figure;
    if (ride !== null) {
      ride.position.set(x, y, z);
      ride.rotation.y = yaw;
      ride.visible = scripts.worn === 0;
    }
    if (beast !== null) {
      // Drawn as tall as the character stands, whatever its species' own size.
      beast.object.position.set(x, y, z);
      beast.object.rotation.y = yaw;
      beast.object.scale.setScalar(tuning.height / beastHeight);
      beast.object.visible = !first && scripts.worn === 0;
      beast.update(dt, sim.speed, tuning.runSpeed, time, false);
      stage.shadowsDirty ||= sim.speed > 0.1;
    }
    scripts.dress(x, y, z, yaw);
    // A flat view stands far back to hold its span, so the fog starts from its distance, not the camera.
    const { view: seen } = arms.play;
    if (stage.scene.fog instanceof Fog) {
      const back = seen === 'top' || seen === 'side' || seen === 'fixed' ? view.distance : 0;
      stage.scene.fog.near = back + (stage.look.fog * 3) / 10;
      stage.scene.fog.far = back + stage.look.fog;
    }
    renderer.render(stage.scene, view.camera);
  };

  /**
   * Moves the game on by a frame's time, with the stick and the buttons as they are.
   *
   * @param dt Seconds.
   * @param moveX The stick, right.
   * @param moveY The stick, forward.
   * @param trigger The action's buttons.
   * @param zoom Whether zoom is held.
   */
  const advance = (dt: number, moveX: number, moveY: number, trigger: Trigger, zoom: boolean): void => {
    // A dialog or an end screen holds the game still.
    if (screen.blocked) {
      return;
    }
    time += dt;
    aimLine();
    scripts.fireHeld = trigger.held;
    scripts.firePressed ||= trigger.pressed;
    scripts.frame(dt);
    if (unsettled) {
      unsettled = false;
      settle();
    }
    props.animate(time, dt);
    const player = { x: sim.x, y: sim.y, z: sim.z };
    if (life.update(dt, time, player, world, (biter) => {
      arms.bitten();
      scripts.bitten(biter);
    })) {
      stage.shadowsDirty = true;
    }
    if (props.solidMoved) {
      props.solidMoved = false;
      carryPlayer();
      rebuildWorld();
    }
    arms.update(dt, trigger, view.camera, world, view.reach, zoom, lite);
    if (arms.play.action === 'cast') {
      const tip = new Vector3(sim.x, sim.y + tuning.height * 1.15, sim.z);
      const [ax, az] = arms.line === null ? [Math.sin(view.yaw), Math.cos(view.yaw)] : [arms.line.along[0], arms.line.along[2]];
      tip.x += ax * 0.8;
      tip.z += az * 0.8;
      angler.update(dt, time, trigger, tip, [ax / (Math.hypot(ax, az) || 1), az / (Math.hypot(ax, az) || 1)]);
    }
    controls.sensitivity = 1 / arms.zoomed;
    effects.update(dt, (px, pz, below) => supportHeight(world, px, pz, 0, below));
    const sin = Math.sin(view.yaw);
    const cos = Math.cos(view.yaw);
    const { move, view: seen } = arms.play;
    // A vehicle and a lane runner read the stick as it is pushed; the rest move as the view sees.
    if (move === 'drive' || move === 'lanes') {
      sim.setMove(moveX, moveY);
    } else {
      sim.setMove(sin * moveY - cos * moveX, cos * moveY + sin * moveX);
    }
    if (move === 'fly') {
      // Seen from above, a flyer stays at its height: climbing would only move it toward the camera.
      const climb = (controls.jumpHeld ? 1 : 0) - (controls.down.has('ShiftLeft') ? 1 : 0);
      sim.setLift(seen === 'side' ? moveY : seen === 'top' || seen === 'fixed' ? 0 : climb);
    }
    accumulator += dt;
    while (accumulator >= STEP) {
      sim.step();
      accumulator -= STEP;
    }
  };

  /**
   * One frame: read the controls, advance the simulation in fixed steps, draw.
   *
   * @param now The frame's time in milliseconds.
   */
  const frame = (now: number): void => {
    if (paused) {
      return;
    }
    frameRequest = requestAnimationFrame(frame);
    const dt = Math.min(MAX_CATCH_UP, Math.max(0, (now - last) / 1000));
    last = now;
    controls.poll(dt);
    controls.takeTurn(turn);
    view.turn(turn[0], turn[1]);
    for (const act of pointer.take()) {
      if (!screen.blocked) {
        scripts.point(act);
      }
    }
    // Side on, a push up jumps as the button does.
    const up = arms.play.view === 'side' && arms.play.move === 'walk' && controls.moveY > 0.6;
    if (up && !pushedUp) {
      sim.pressJump();
    }
    pushedUp = up;
    if (controls.takeJump()) {
      sim.pressJump();
    }
    if (controls.takeJumpRelease() || (!controls.jumpHeld && !pushedUp)) {
      sim.releaseJump();
    }
    if (controls.takeDash()) {
      sim.pressDash();
    }
    const trigger = { pressed: controls.takeFire(), held: controls.fireHeld, reload: controls.takeReload() };
    advance(dt, controls.moveX, controls.moveY, trigger, controls.zoomHeld);
    screen.paint();
    draw(dt);
    frames += 1;
    if (now - fpsSince >= 1000) {
      fps = (frames * 1000) / (now - fpsSince);
      frames = 0;
      fpsSince = now;
    }
  };

  /**
   * What a playtest aims at: a thing by id, or the nearest target still standing.
   *
   * @param aim The step's aim.
   * @returns The thing, or `null`.
   */
  const aimedAt = (aim: string): Entry | null => {
    if (aim !== 'nearest') {
      return props.entries.get(aim) ?? null;
    }
    let best: Entry | null = null;
    let near = Infinity;
    for (const entry of arms.targets()) {
      const done = arms.play.action === 'camera' ? entry.seen : entry.down;
      const distance = Math.hypot(entry.place[0] - sim.x, entry.place[2] - sim.z);
      if (!done && distance < near) {
        best = entry;
        near = distance;
      }
    }
    return best;
  };

  /** Where a point of the world is on screen, as fractions. */
  const onScreen = (x: number, y: number, z: number): Spot => {
    view.camera.updateMatrixWorld();
    const seen = new Vector3(x, y, z).project(view.camera);
    return [(seen.x + 1) / 2, (1 - seen.y) / 2];
  };

  /**
   * Where on screen a tap reaches a thing: its middle, or where something stands before that, another
   * part of it, as a player clicks what shows.
   *
   * @param id The thing's id.
   * @param past A thing looked through, the one being dragged.
   * @returns The place and what a tap there reaches, or `null` for no such thing.
   */
  const spotOf = (id: string, past: Entry | null = null): { spot: Spot; reaches: Entry | null } | null => {
    const entry = props.entries.get(id);
    if (entry === undefined || entry.hidden) {
      return null;
    }
    const [x, y, z] = props.placeOf(entry);
    const [width, height, depth] = entry.thing.size;
    let first: { spot: Spot; reaches: Entry | null } | null = null;
    for (const [dx, dy, dz] of [[0, 0.5, 0], [0, 1, 0], [0, 1, -0.35], [-0.38, 1, 0], [0.38, 1, 0], [-0.38, 1, -0.38], [0.38, 1, -0.38], [0, 1, 0.38]] as const) {
      const spot = onScreen(x + dx * width, y + dy * height, z + dz * depth);
      const reaches = pick(spot, past).entry;
      first ??= { spot, reaches };
      if (reaches === entry) {
        return { spot, reaches };
      }
    }
    return first;
  };

  /**
   * The screen place a step or a solver names, saying why where a tap there would miss.
   *
   * @param target A thing's id or a place.
   * @param problems Where to say so.
   * @param past A thing looked through.
   * @returns The place, or `null` where there is none.
   */
  const spotFor = (target: Target3, problems: GameProblem[], past: Entry | null = null): Spot | null => {
    if (typeof target !== 'string') {
      return target.length === 3 ? onScreen(...target) : target;
    }
    const found = spotOf(target, past);
    const say = (message: string): void => {
      if (!problems.some((problem) => problem.where === target)) {
        problems.push({ where: target, message });
      }
    };
    if (found === null) {
      say(`Nothing shows with the id "${target}".`);
      return null;
    }
    const { spot, reaches } = found;
    if (spot[0] < 0 || spot[0] > 1 || spot[1] < 0 || spot[1] > 1) {
      say('It is off the screen, so a player cannot tap it.');
    } else if (reaches !== null && reaches.thing.id !== target) {
      say(`A tap there reaches "${reaches.thing.id}", which covers it.`);
    }
    return spot;
  };

  /** Taps or drags as a player would. */
  const act = (acts: readonly Exclude<PointerAct, { kind: 'swipe' }>[]): void => {
    for (const one of acts) {
      if (!screen.blocked) {
        pointer.at = one.kind === 'drop' ? one.to : one.at;
        scripts.point(one);
      }
    }
  };

  /** A tap and a drag named by things or screen places. */
  const touchTargets = (
    tap: Target3 | undefined,
    drag: readonly [Target3, Target3] | undefined,
    problems: GameProblem[],
  ): void => {
    if (tap !== undefined) {
      const at = spotFor(tap, problems);
      if (at !== null) {
        act([{ kind: 'tap', at }]);
      }
    }
    if (drag !== undefined) {
      const from = spotFor(drag[0], problems);
      if (from !== null) {
        act([{ kind: 'grab', at: from }]);
        // Where it lands is asked with the thing already lifted, so it does not cover its own target.
        const lifted = typeof drag[0] === 'string' ? (props.entries.get(drag[0]) ?? null) : pick(from, null).entry;
        const to = spotFor(drag[1], problems, lifted);
        act([{ kind: 'drop', from, to: to ?? from }]);
      }
    }
  };

  /** Puts a key down or lets it go, as the keyboard would. */
  const key = (code: string, down: boolean): void => {
    window.dispatchEvent(new KeyboardEvent(down ? 'keydown' : 'keyup', { code }));
  };

  /**
   * The stick that takes the player toward a place by the game's own way of moving.
   *
   * @param x The place's x.
   * @param y Its height.
   * @param z Its z.
   * @param frame Which frame it is, since a lane changes on a push, not while one is held.
   * @returns The stick, and whether the place is reached.
   */
  const steer = (x: number, y: number, z: number, frame: number, arrived?: number): { stick: [number, number]; there: boolean } => {
    const { move, view: seen, cell } = arms.play;
    const dx = x - sim.x;
    const dz = seen === 'side' ? 0 : z - sim.z;
    const far = Math.hypot(dx, dz, seen === 'side' && move === 'fly' ? y - sim.y : 0);
    if (move === 'drive') {
      const off = Math.atan2(Math.sin(Math.atan2(dx, dz) - sim.yaw), Math.cos(Math.atan2(dx, dz) - sim.yaw));
      return { stick: [Math.max(-1, Math.min(1, -off * 2)), Math.abs(off) > 1 ? 0.5 : 1], there: far < DRIVEN_PAST };
    }
    if (move === 'lanes') {
      const right = sim.motive.ahead === 1 ? -dx : dx;
      return { stick: [Math.abs(right) > cell / 2 && frame % 6 === 0 ? Math.sign(right) : 0, 0], there: Math.abs(z - sim.z) < ARRIVED };
    }
    const near = arrived ?? (move === 'grid' ? cell / 2 : ARRIVED);
    if (far < near) {
      return { stick: [0, 0], there: true };
    }
    if (seen === 'side') {
      return { stick: [Math.sign(dx) * Math.min(1, Math.abs(dx)), move === 'fly' ? Math.max(-1, Math.min(1, y - sim.y)) : 0], there: false };
    }
    const [wx, wz] = [dx / far, dz / far];
    const sin = Math.sin(view.yaw);
    const cos = Math.cos(view.yaw);
    return { stick: [-cos * wx + sin * wz, sin * wx + cos * wz], there: false };
  };

  /**
   * Plays the game through steps at once, and starts it over before and after.
   *
   * @param id The request's id.
   * @param steps The steps.
   */
  const playtest = (id: string, steps: readonly PlayStep[]): void => {
    sounds.muted = true;
    const problems: GameProblem[] = [];
    // A playtest is the same round every time and leaves what the player kept as it was.
    const kept = new Map(memory);
    memory.clear();
    playing = true;
    random = seeded('playtest');
    restart();
    accumulator = 0;
    draw(0);
    const taking: { picture: Promise<Blob | null> } = { picture: Promise.resolve(null) };
    const snap = (): void => {
      draw(0);
      taking.picture = new Promise((resolve) => {
        canvas.toBlob(resolve, 'image/png');
      });
    };
    const dt = 1 / PLAY_RATE;
    let played = 0;
    let spent = 0;
    let timed = 0;
    let hits = 0;
    let wasHeld = false;
    let after = 0;
    let nearest = Infinity;
    let led: { target: Entry; x: number; z: number } | null = null;
    const over = (): boolean => arms.won || screen.outcome !== null;
    try {
      for (const step of steps) {
        const count = Math.round(Math.min(step.seconds, PLAY_SECONDS - played) * PLAY_RATE);
        const route = step.to === undefined ? [] : [step.to].flat();
        const reached = new Set<string>();
        let solved: SolveMove | null = null;
        let corner: [number, number, number] | null = null;
        const held = new Set<string>();
        const hold = (code: string | undefined): void => {
          for (const old of held) {
            if (old !== code) {
              key(old, false);
              held.delete(old);
            }
          }
          if (code !== undefined && !held.has(code)) {
            held.add(code);
            key(code, true);
          }
        };
        if (step.aim !== undefined && step.aim !== 'nearest' && !props.entries.has(step.aim)) {
          problems.push({ where: step.aim, message: `Nothing has the id "${step.aim}" to aim at.` });
        }
        if (step.button !== undefined && step.when === undefined && !screen.press(step.button)) {
          problems.push({ where: step.button, message: `No button says "${step.button}".` });
        }
        if (step.jump === true) {
          sim.pressJump();
        }
        if (step.when === undefined) {
          if (step.key !== undefined) {
            hold(step.key);
          }
          touchTargets(step.tap, step.drag, problems);
        }
        for (let i = 0; i < count && !over(); i += 1) {
          // A start or level screen is answered with its first choice, as a player goes on.
          if (screen.blocked) {
            const [first] = screen.choices;
            if (first !== undefined) {
              screen.press(first);
            }
          }
          let [moveX, moveY] = step.move ?? [0, 0];
          let fire = step.fire === true;
          if (step.solve === true && i % 6 === 0) {
            solved = scripts.solve();
            // Let go first, so a key named twice is pressed twice.
            hold(undefined);
            hold(solved?.key);
            if (solved !== null) {
              /** A target as a tap or a drag takes it, a world place becoming where it shows. */
              const named = (value: Target3 | { id: string }): Target3 =>
                Array.isArray(value) || typeof value === 'string' ? value : value.id;
              if (solved.button !== undefined) {
                screen.press(solved.button);
              }
              if (solved.jump === true) {
                sim.pressJump();
              }
              const drag = solved.drag;
              let onto: Target3 | undefined;
              if (drag !== undefined) {
                onto = named(drag[1]);
              }
              touchTargets(
                solved.tap === undefined ? undefined : named(solved.tap),
                drag === undefined || onto === undefined ? undefined : [named(drag[0]), onto],
                problems,
              );
            }
          }
          if (solved !== null) {
            [moveX, moveY] = solved.move ?? [moveX, moveY];
            fire ||= solved.fire === true;
          }
          if (step.when !== undefined) {
            const mark = props.entries.get(step.at ?? '');
            for (const entry of mark === undefined ? [] : props.entries.values()) {
              if (!entry.thing.id.startsWith(step.when) || entry.thing.id === step.at || entry.hidden || reached.has(entry.thing.id)) {
                continue;
              }
              const [x, , z] = props.placeOf(entry);
              const [mx, , mz] = mark === undefined ? [x, 0, z] : props.placeOf(mark);
              if (Math.hypot(x - mx, z - mz) < WHEN_NEAR) {
                reached.add(entry.thing.id);
                if (step.button !== undefined) {
                  screen.press(step.button);
                }
                hold(undefined);
                hold(step.key);
                touchTargets(step.tap, step.drag, problems);
              }
            }
          }
          // Keys held by a step or a solver move and fire as they do from the keyboard.
          controls.poll(dt);
          if (held.size > 0) {
            if (step.move === undefined && solved?.move === undefined) {
              [moveX, moveY] = [controls.moveX, controls.moveY];
            }
            if (controls.takeJump()) {
              sim.pressJump();
            }
            fire ||= controls.fireHeld;
          }
          let goal = route[0];
          if (solved?.to !== undefined) {
            goal = Array.isArray(solved.to) ? undefined : typeof solved.to === 'string' ? solved.to : solved.to.id;
          }
          const spot = solved !== null && Array.isArray(solved.to) ? solved.to : null;
          const destination = goal === undefined ? null : props.entries.get(goal);
          if (goal !== undefined && destination === undefined && solved === null) {
            problems.push({ where: goal, message: `Nothing has the id "${goal}" to go to.` });
            route.shift();
          }
          if (destination != null || spot !== null) {
            const [x, y, z] = spot ?? (destination == null ? [sim.x, sim.y, sim.z] : props.placeOf(destination));
            // On foot it goes round what is solid, a corner at a time.
            if (arms.play.move === 'walk' && arms.play.view !== 'side') {
              const place: [number, number, number] = [sim.x, sim.y, sim.z];
              const r = footprintRadius(tuning.height);
              if (i % 6 === 0 || (corner !== null && Math.hypot(corner[0] - sim.x, corner[2] - sim.z) < 0.25)) {
                corner = walkable(world, place, [x, sim.y, z], r) ? null : (nav.path(world, place, [x, sim.y, z], r)[0] ?? null);
              }
            } else {
              corner = null;
            }
            const within = solved?.within ?? undefined;
            const straight = steer(x, y, z, i, within);
            const way = corner === null || straight.there ? straight : { stick: steer(corner[0], y, corner[2], i, 0.05).stick, there: false };
            [moveX, moveY] = way.stick;
            if (way.there && solved === null) {
              route.shift();
            }
          }
          const target = step.aim === undefined ? (arms.play.action === 'cast' && fire ? aimedAt('nearest') : null) : aimedAt(step.aim);
          if (step.turn !== undefined) {
            view.turn((-step.turn * Math.PI) / 180 / count, 0);
          }
          let aimed = true;
          let distance = 0;
          if (target !== null) {
            const [x, y, z] = props.placeOf(target);
            // A shot that flies is led by where the target will be when it arrives.
            const flight = arms.play.speed > 0 ? Math.hypot(x - sim.x, z - sim.z) / arms.play.speed : 0;
            const lead = led?.target === target ? flight / dt : 0;
            const aheadX = led === null ? x : x + (x - led.x) * lead;
            const aheadZ = led === null ? z : z + (z - led.z) * lead;
            led = { target, x, z };
            distance = Math.hypot(x - sim.x, z - sim.z);
            view.update(dt, sim.x, sim.y, sim.z, tuning, world);
            if (view.perspective === 'flat') {
              const at = new Vector3(aheadX, y + target.thing.size[1] / 2, aheadZ).project(view.camera);
              pointer.at = [(at.x + 1) / 2, (1 - at.y) / 2];
              pointer.seen = true;
              // A craft whose nose is fixed lines up under what it shoots.
              if (step.move === undefined && arms.play.move === 'fly') {
                moveX = Math.max(-1, Math.min(1, x - sim.x));
                aimed = Math.abs(x - sim.x) < 1;
              }
            } else {
              view.lookAt(aheadX, y + target.thing.size[1] * 0.6, aheadZ);
              view.update(dt, sim.x, sim.y, sim.z, tuning, world);
              view.lookAt(aheadX, y + target.thing.size[1] * 0.6, aheadZ);
              if (arms.play.action !== 'cast') {
                if (step.move === undefined && distance > Math.min(PLAY_NEAR, arms.play.range * 0.8)) {
                  moveY = 1;
                  aimed = distance < arms.play.range * 0.8;
                }
                // Something that is no target stands in the line, as a tree does: step around it as a player would.
                const covering = arms.aimed(view.camera, world, view.reach)?.entry;
                if (step.move === undefined && covering?.thing.shape === 'scenery') {
                  moveX = 1;
                  aimed = false;
                }
              }
            }
          } else {
            view.update(dt, sim.x, sim.y, sim.z, tuning, world);
          }
          let trigger: Trigger;
          if (arms.play.action === 'cast' && fire) {
            const wanted = angler.ideal(distance);
            trigger = { pressed: wanted.pressed && !wasHeld, held: wanted.held, reload: false };
            wasHeld = wanted.pressed;
          } else {
            const down = fire && aimed && (step.aim !== 'nearest' || target !== null);
            // A press each time the action is ready, so one that is not automatic keeps firing.
            trigger = { pressed: down && (!wasHeld || i % Math.max(1, Math.ceil(arms.play.cooldown * PLAY_RATE)) === 0), held: down, reload: false };
            wasHeld = down;
          }
          const measured = i % 10 === 0;
          const started = performance.now();
          const before = strikes;
          advance(dt, moveX, moveY, trigger, step.zoom === true);
          if (measured) {
            draw(dt);
            renderer.getContext().finish();
            spent += performance.now() - started;
            timed += 1;
          }
          if (strikes !== before) {
            hits += 1;
            if (struckAt < nearest) {
              nearest = struckAt;
              after = 4;
            }
          } else if (after > 0) {
            after -= 1;
            if (after === 0) {
              // A few frames on, while the burst is still in the air.
              snap();
            }
          }
          played += dt;
        }
        hold(undefined);
        if (over() || played >= PLAY_SECONDS) {
          break;
        }
      }
      if (hits === 0 || after > 0) {
        // Nothing was hit, so the picture is of where it ended, or the goal was reached before the
        // last hit's picture was taken.
        const frames = hits === 0 ? 18 : after;
        for (let i = 0; i < frames; i += 1) {
          advance(dt, 0, 0, { pressed: false, held: false, reload: false }, steps.at(-1)?.zoom === true);
          view.update(dt, sim.x, sim.y, sim.z, tuning, world);
        }
        snap();
      }
    } catch (error) {
      problems.push({ where: 'playtest', message: describe(error) });
    }
    const facts: PlayFacts = {
      seconds: Math.round(played * 10) / 10,
      shots: arms.shots,
      hits: arms.hits,
      down: arms.fallen,
      left: arms.left(),
      ammo: arms.armed && arms.play.ammo > 0 ? arms.ammo : null,
      won: arms.won || screen.outcome === 'won',
      lost: screen.outcome === 'lost',
      position: [sim.x, sim.y, sim.z],
      hud: [...scripts.hudLines, ...screen.statLines, ...(arms.bannerText === '' ? [] : [arms.bannerText]), ...(screen.dialogText === '' ? [] : [screen.dialogText])],
      problems: [...problems, ...worldProblems, ...scripts.reported],
      end: screen.ending,
      frameMs: timed === 0 ? 0 : Math.round((spent / timed) * 10) / 10,
    };
    const answer = (png: ArrayBuffer | null): void => {
      post({ moodyGame: 'played', id, facts, png }, png === null ? [] : [png]);
    };
    // The picture is taken already; the round starts over for the person at once.
    memory.clear();
    for (const [name, value] of kept) {
      memory.set(name, value);
    }
    playing = false;
    random = Math.random;
    restart();
    sounds.muted = false;
    accumulator = 0;
    last = performance.now();
    draw(0);
    taking.picture
      .then((blob) => (blob === null ? null : blob.arrayBuffer()))
      .then(answer, () => {
        answer(null);
      });
  };

  /**
   * Fits the drawing to the frame's size and pixel ratio, and redraws a paused game, whose canvas
   * the new size cleared. A frame of no size keeps the camera's last shape, which has none to take.
   */
  const fit = (): void => {
    const width = window.innerWidth;
    const height = window.innerHeight;
    renderer.setPixelRatio(pixelRatio());
    renderer.setSize(width, height, false);
    frameUp();
    if (paused) {
      draw(0);
    }
  };
  window.addEventListener('resize', fit);

  /**
   * Ends the bottom stack left of the touch buttons and the ammo, and tells the camera what of the
   * screen's height the two rows of the screen's words cover.
   */
  const frameUp = (): void => {
    const width = window.innerWidth;
    const height = window.innerHeight;
    if (width <= 0 || height <= 0) {
      return;
    }
    const bottom = bottomBar();
    let edge = width - 12;
    for (const pad of document.querySelectorAll<HTMLElement>('.touch.on .pad, .ammo')) {
      const box = pad.getBoundingClientRect();
      if (box.width > 0 && box.height > 0 && box.left > width / 3) {
        edge = Math.min(edge, box.left - 8);
      }
    }
    bottom.style.right = `${width - edge}px`;
    const stack = bottom.getBoundingClientRect();
    view.resize(width / height, Math.max(0, topBar().getBoundingClientRect().bottom) / height, stack.height > 0 ? (height - stack.top) / height : 0);
  };
  const framed = new ResizeObserver(() => {
    frameUp();
    if (paused) {
      draw(0);
    }
  });
  framed.observe(topBar());
  framed.observe(bottomBar());

  /**
   * Stops or resumes the clock and drawing.
   *
   * @param stop Whether to stand still.
   */
  const pause = (stop: boolean): void => {
    if (stop === paused) {
      return;
    }
    paused = stop;
    sounds.hold(stop);
    if (stop) {
      cancelAnimationFrame(frameRequest);
      controls.clear();
      fps = 0;
    } else {
      // What was pressed while the game stood still is not played on resume.
      controls.clear();
      last = performance.now();
      fpsSince = last;
      frames = 0;
      frameRequest = requestAnimationFrame(frame);
    }
  };

  /**
   * Draws the frame as it is now and answers with it as PNG.
   *
   * @param id The request's id.
   */
  const screenshot = (id: string): void => {
    if (canvas.width === 0 || canvas.height === 0) {
      post({ moodyGame: 'screenshot', id, png: null });
      return;
    }
    draw(0);
    // The drawing buffer is read before the browser presents it, so it still holds this frame.
    canvas.toBlob((blob) => {
      if (blob === null) {
        post({ moodyGame: 'screenshot', id, png: null });
        return;
      }
      blob.arrayBuffer().then(
        (png) => {
          post({ moodyGame: 'screenshot', id, png }, [png]);
        },
        () => {
          post({ moodyGame: 'screenshot', id, png: null });
        },
      );
    }, 'image/png');
  };

  /**
   * What the game reports of itself.
   *
   * @returns The state.
   */
  const state = (): GameState => ({
    tier: cast.tier,
    clips: cast.clips,
    position: [sim.x, sim.y, sim.z],
    facing: [Math.sin(sim.yaw), 0, Math.cos(sim.yaw)],
    speed: sim.speed,
    grounded: sim.grounded,
    fps: Math.round(fps * 10) / 10,
    paused,
    things: props.entries.size,
    scripts: scripts.names,
    problems: [...worldProblems, ...scripts.reported],
    hud: scripts.hudLines,
  });

  let applying: Promise<void> = Promise.resolve();
  /**
   * Applies a world: the look in place, then the things' difference, then the simulation's world.
   *
   * @param message The `apply`.
   * @returns What could not be drawn as given.
   */
  const applyWorld = async (message: ApplyMessage): Promise<GameProblem[]> => {
    const read = readWorld(message.world);
    props.setFiles(new Map(message.files.map((file) => [file.name, file.bytes])));
    const lookChanged = JSON.stringify(read.look) !== JSON.stringify(stage.look);
    const moved = read.look.spawn.join() !== stage.look.spawn.join();
    if (lookChanged) {
      applyLook(stage, read.look);
    }
    const loaded = await props.applyWorld(read.things);
    life.prune();
    takePlay(message.world?.play ?? {});
    const entries = [...props.entries.values()];
    const reflective = entries.some((entry) => entry.modelKey === null && (entry.thing.metal > 0 || entry.thing.rough < 1));
    const glints = entries.filter((entry) => entry.thing.light > 0).map((entry) => ({ color: entry.thing.color, at: entry.thing.at }));
    const glintKey = JSON.stringify(glints);
    if (reflective && (stage.environment === null || lookChanged || glintKey !== reflected)) {
      reflectSky(stage, renderer, glints);
      reflected = glintKey;
    }
    if (lookChanged || reflective) {
      props.applyLook();
    }
    rebuildWorld();
    // A new start is where the player is put: left where it stood it may be on top of a new wall.
    if (moved) {
      sim.restart();
    }
    return [...read.problems, ...loaded];
  };

  /**
   * Takes an `apply`: the knobs at once; the character, the world, and the scripts after any
   * earlier `apply` has settled.
   *
   * @param message The message.
   */
  const apply = (message: ApplyMessage): void => {
    asked = message.tuning;
    tuning = resolveTuning(asked);
    sim.setTuning(tuning);
    cast.face(tuning.facing);
    applying = applying.then(async () => {
      const [settled, problems]: [Settled, GameProblem[]] = await Promise.all([
        cast
          .apply(message.character, tuning.facing)
          .catch((error: unknown) => ({ tier: cast.tier, clips: cast.clips, error: describe(error) }))
          .finally(() => {
            readable(cast.body);
          }),
        applyWorld(message).catch((error: unknown) => [{ where: 'world', message: describe(error) }]),
      ]);
      worldProblems = problems;
      if (memory.size === 0) {
        for (const [key, value] of Object.entries(message.saved ?? {})) {
          memory.set(key, value);
        }
      }
      scripts.apply(message.scripts);
      settle();
      unsettled = true;
      await afterFrames();
      post({ moodyGame: 'applied', rev: message.rev, ...settled, problems: [...worldProblems, ...scripts.reported] });
    });
  };

  window.addEventListener('message', (event) => {
    if (event.source !== window.parent) {
      return;
    }
    const request = toStudioMessage(event.data);
    if (request === null) {
      return;
    }
    switch (request.moodyGame) {
      case 'apply':
        apply(request);
        break;
      case 'screenshot':
        screenshot(request.id);
        break;
      case 'state':
        post({ moodyGame: 'state', id: request.id, state: state() });
        break;
      case 'pause':
        pause(request.paused);
        break;
      case 'play':
        void applying.then(() => {
          playtest(request.id, request.steps);
        });
        break;
    }
  });

  fit();
  draw(0);
  post({ moodyGame: 'ready', ms: Math.round(performance.now() - STARTED) });
  frameRequest = requestAnimationFrame(frame);
}

start();
