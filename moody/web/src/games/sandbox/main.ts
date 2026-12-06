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
 * controls, and a one-line hint of the controls that fades at the first input), draws the world
 * and the stand-in at once, and says `ready`. From then on it answers the studio's messages, read
 * through `toStudioMessage` and taken only from the frame's parent: `apply` (the character and
 * the tuning knobs; one at a time, in order, each answered by `applied`), `screenshot` (a PNG of
 * the frame as it is drawn now), `state`, and `pause`. A failure nobody asked about is posted as
 * `error`; where WebGL cannot start, the page says so in a sentence, posts `error` and `ready`,
 * and answers each request with the stand-in and no picture, so the studio is never left waiting.
 *
 * The loop keeps the simulation (`sim.ts`) apart from drawing. Each frame it reads the controls
 * once, turns the stick into a world direction by the camera's yaw, hands that and the button
 * presses to the simulation through its named inputs, and advances it in fixed steps from an
 * accumulator, which is capped so that a stalled tab drops time instead of racing to catch up.
 * It then draws the player between its last two steps (by the accumulator's remainder), so motion
 * is smooth at any refresh rate. Nothing on that path allocates or reads page layout: the screen's
 * size is read when it changes.
 *
 * Drawing is kept light enough for a phone: the pixel ratio is capped (lower on a touch screen),
 * antialiasing is on only where the pixels are coarse enough to need it, the world's shadow map
 * is drawn once, and the character's shadow is a blob.
 * @module
 */
import { STARTED } from './clock';
import { WebGLRenderer } from 'three';
import { toStudioMessage, type ApplyMessage, type GameMessage, type GameState } from '../bridge';
import { OrbitCamera } from './camera';
import { Cast, type Settled } from './cast';
import type { Motion } from './figure';
import { Controls } from './input';
import { buildStage, placeBlob } from './scene';
import { Simulation, STEP } from './sim';
import { DEFAULTS, resolveTuning } from './tuning';
import { PLAYGROUND } from './world';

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

/** Posts failures nobody asked about to the studio. */
function reportFailures(): void {
  window.addEventListener('error', (event) => {
    post({ moodyGame: 'error', message: event.message || 'The game stopped with an error.' });
  });
  window.addEventListener('unhandledrejection', (event) => {
    post({ moodyGame: 'error', message: describe(event.reason) });
  });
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
        post({ moodyGame: 'applied', rev: request.rev, tier: 'stand-in', clips: [], error: message });
        break;
      case 'screenshot':
        post({ moodyGame: 'screenshot', id: request.id, png: null });
        break;
      case 'state':
        post({
          moodyGame: 'state',
          id: request.id,
          state: { tier: 'stand-in', clips: [], position: [0, 0, 0], speed: 0, grounded: true, fps: 0, paused },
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

/** Starts the game. */
function start(): void {
  reportFailures();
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
  const world = PLAYGROUND;
  const stage = buildStage(world, lite, anisotropy);
  const view = new OrbitCamera(1);
  const sim = new Simulation(world, tuning);
  const cast = new Cast(renderer, stage.scene, view.camera, lite, anisotropy);
  const hideHint = showHint(lite);
  const controls = new Controls(canvas, hideHint);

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
    speed: sim.speed,
    grounded: sim.grounded,
    fps: Math.round(fps * 10) / 10,
    paused,
  });

  let applying: Promise<void> = Promise.resolve();
  /**
   * Takes an `apply`: the knobs at once, the character after any earlier one has settled.
   *
   * @param message The message.
   */
  const apply = (message: ApplyMessage): void => {
    tuning = resolveTuning(message.tuning);
    sim.setTuning(tuning);
    cast.face(tuning.facing);
    applying = applying.then(async () => {
      let settled: Settled;
      try {
        settled = await cast.apply(message.character, tuning.facing);
      } catch (error) {
        settled = { tier: cast.tier, clips: cast.clips, error: describe(error) };
      }
      post({ moodyGame: 'applied', rev: message.rev, ...settled });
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
