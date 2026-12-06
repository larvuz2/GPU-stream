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
 * frame's parent: `apply` (the character, the tuning knobs, the world, and the scripts; one at a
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
import { WebGLRenderer } from 'three';
import { toStudioMessage, type ApplyMessage, type GameMessage, type GameProblem, type GameState } from '../bridge';
import { OrbitCamera } from './camera';
import { Cast, type Settled } from './cast';
import type { Motion } from './figure';
import { Controls } from './input';
import { Props, type Entry } from './props';
import { addBlob, applyLook, buildStage, placeBlob, reflectSky } from './scene';
import { ScriptHost } from './scripts';
import { footprintRadius, Simulation, STEP } from './sim';
import { columnOf, FLOOR_TOP, readWorld, solidWorld } from './things';
import { DEFAULTS, resolveTuning } from './tuning';

/** The most time the loop catches up in one frame, in seconds; more is dropped rather than raced through. */
const MAX_CATCH_UP = 0.1;

/**
 * The page's own styles: the canvas filling the frame, the hint, and the touch controls, kept clear
 * of a phone's notch. The hint sits at the bottom, since the studio draws over the frame's top left;
 * on a touch screen it takes the lower left corner, left of the Dash and Jump buttons.
 */
const STYLE = `
html, body { margin: 0; height: 100%; overflow: hidden; background: #1c1f24; touch-action: none;
  -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent; }
canvas.game { position: fixed; inset: 0; width: 100%; height: 100%; display: block; outline: none; }
.hint { position: fixed; left: 50%; bottom: calc(env(safe-area-inset-bottom) + 14px); transform: translateX(-50%);
  max-width: calc(100% - 32px); box-sizing: border-box; padding: 7px 14px; border-radius: 999px;
  background: rgba(24, 28, 34, 0.55); color: #fff; font: 500 13px/1.35 system-ui, -apple-system, 'Segoe UI', sans-serif;
  text-align: center; pointer-events: none; transition: opacity 0.8s ease; }
.hint.corner { left: calc(env(safe-area-inset-left) + 16px); transform: none; max-width: calc(50% - 24px);
  text-align: left; border-radius: 14px; }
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
.hud { position: fixed; right: calc(env(safe-area-inset-right) + 12px); top: calc(env(safe-area-inset-top) + 12px);
  max-width: calc(60% - 12px); box-sizing: border-box; padding: 6px 12px; border-radius: 12px; display: none;
  background: rgba(24, 28, 34, 0.55); color: #fff; font: 600 14px/1.4 system-ui, -apple-system, 'Segoe UI', sans-serif;
  text-align: right; white-space: pre-line; pointer-events: none; font-variant-numeric: tabular-nums; }
.hud.on { display: block; }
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
  style.textContent = STYLE;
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

/**
 * Shows the controls' hint until the first input.
 *
 * @param touch Whether the screen is a touch screen.
 * @returns A function that fades the hint away.
 */
function showHint(touch: boolean): () => void {
  const hint = document.createElement('div');
  hint.className = touch ? 'hint corner' : 'hint';
  hint.textContent = touch
    ? 'Left side to move · Right side to look'
    : 'W A S D to move · Space to jump · Shift to dash · Drag to look around';
  document.body.append(hint);
  return () => {
    hint.classList.add('gone');
    window.setTimeout(() => {
      hint.remove();
    }, 1000);
  };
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
  document.body.append(hud);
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
  const base = readWorld(null);
  const stage = buildStage(base.look, lite, anisotropy);
  const props = new Props(stage, lite, anisotropy);
  for (const thing of base.things) {
    props.add(thing, null);
  }
  addBlob(stage);
  let world = solidWorld(stage.look, base.things);
  const view = new OrbitCamera(1);
  const sim = new Simulation(world, tuning);
  const cast = new Cast(renderer, stage.scene, view.camera, lite, anisotropy);
  const hideHint = showHint(lite);
  const controls = new Controls(canvas, hideHint);
  /** Seconds of game time, which stands still while the game is paused. */
  let time = 0;
  const scripts = new ScriptHost({ props, sim, height: () => tuning.height, time: () => time, hud: buildHud() });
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
    view.update(dt, x, y, z, tuning, world);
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
    motion.yaw = yaw;
    motion.cameraYaw = view.yaw;
    motion.sideways = -sim.vx * Math.cos(view.yaw) + sim.vz * Math.sin(view.yaw);
    seenJumps = sim.jumps;
    seenLandings = sim.landings;
    cast.body.position.set(x, y, z);
    cast.body.rotation.y = yaw;
    cast.body.scale.setScalar(tuning.height);
    cast.update(motion);
    placeBlob(stage, world, x, y, z, tuning.height);
    renderer.render(stage.scene, view.camera);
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
    time += dt;
    scripts.frame(dt);
    props.animate(time);
    if (props.solidMoved) {
      props.solidMoved = false;
      carryPlayer();
      rebuildWorld();
    }
    controls.takeTurn(turn);
    view.turn(turn[0], turn[1]);
    const sin = Math.sin(view.yaw);
    const cos = Math.cos(view.yaw);
    sim.setMove(sin * controls.moveY - cos * controls.moveX, cos * controls.moveY + sin * controls.moveX);
    if (controls.takeJump()) {
      sim.pressJump();
    }
    if (controls.takeJumpRelease() || !controls.jumpHeld) {
      sim.releaseJump();
    }
    if (controls.takeDash()) {
      sim.pressDash();
    }
    accumulator += dt;
    while (accumulator >= STEP) {
      sim.step();
      accumulator -= STEP;
    }
    draw(dt);
    frames += 1;
    if (now - fpsSince >= 1000) {
      fps = (frames * 1000) / (now - fpsSince);
      frames = 0;
      fpsSince = now;
    }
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
    if (width > 0 && height > 0) {
      view.resize(width / height);
    }
    if (paused) {
      draw(0);
    }
  };
  window.addEventListener('resize', fit);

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
    if (lookChanged) {
      applyLook(stage, read.look);
    }
    const loaded = await props.applyWorld(read.things);
    const entries = [...props.entries.values()];
    const reflective = entries.some((entry) => entry.modelFile === null && (entry.thing.metal > 0 || entry.thing.rough < 1));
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
    return [...read.problems, ...loaded];
  };

  /**
   * Takes an `apply`: the knobs at once; the character, the world, and the scripts after any
   * earlier `apply` has settled.
   *
   * @param message The message.
   */
  const apply = (message: ApplyMessage): void => {
    tuning = resolveTuning(message.tuning);
    sim.setTuning(tuning);
    cast.face(tuning.facing);
    applying = applying.then(async () => {
      const [settled, problems]: [Settled, GameProblem[]] = await Promise.all([
        cast.apply(message.character, tuning.facing).catch((error: unknown) => ({ tier: cast.tier, clips: cast.clips, error: describe(error) })),
        applyWorld(message).catch((error: unknown) => [{ where: 'world', message: describe(error) }]),
      ]);
      worldProblems = problems;
      scripts.apply(message.scripts);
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
    }
  });

  fit();
  draw(0);
  post({ moodyGame: 'ready', ms: Math.round(performance.now() - STARTED) });
  frameRequest = requestAnimationFrame(frame);
}

start();
