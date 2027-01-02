/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The player's controls: keyboard, mouse, gamepad, and touch, gathered into one stick, one look,
 * and the buttons that the loop reads once a frame.
 *
 * - Keyboard: W A S D or the arrows move (a full push, so the character runs), Alt held walks,
 *   Space jumps, Shift dashes. Keys are read by their position (`code`), so every layout plays the
 *   same, and a held key's repeats are ignored.
 * - Mouse: a drag anywhere turns the camera. In a game with an action ({@link Controls.arm}) a
 *   click takes the pointer (where the frame may lock it), so the mouse looks and the button fires,
 *   held for an automatic one; where it cannot be locked, a click that did not drag fires. The
 *   right button or Z zooms, F or Enter fires, and R reloads.
 * - Gamepad (the standard mapping): the left stick moves, with how far it is pushed choosing walk
 *   or run, the right stick turns the camera, A jumps, B or X dashes. Gamepads are polled only
 *   once one has connected. With an action the right trigger fires, the left zooms, and Y reloads.
 * - A game that moves no one ({@link Controls.shape}) has no joystick, Jump, or Dash, and one seen
 *   flat takes no camera drag and never locks the pointer: its taps and drags are the game's own
 *   (`pointer.ts`).
 * - Touch: a joystick appears where the left thumb lands on the left half of the screen, a drag
 *   on the right half turns the camera, and two buttons at the lower right jump and dash. The
 *   touch controls show on a touch screen, or from the first touch. With an action there is a
 *   Fire button, which also aims when dragged, and a Zoom button where it has a zoom.
 *
 * Every pointer is captured on its own (`setPointerCapture`) and tracked by its id, and whatever it
 * held is let go on `pointerup`, `pointercancel`, or `lostpointercapture`, so no direction or
 * button sticks when a finger leaves the screen or the browser takes the gesture. Leaving the
 * frame (`blur`, a hidden page) lets go of everything. Handlers write plain numbers and nothing
 * here reads page layout during a frame: the screen's width is read when it changes.
 * @module
 */

/** How far the touch joystick's knob travels from its center, in CSS pixels. */
const STICK_RADIUS = 56;
/** The stick's dead zone, as a share of its travel, so a resting thumb or a worn stick does not creep. */
const DEAD_ZONE = 0.14;
/** Radians the camera turns per CSS pixel of mouse drag. */
const MOUSE_TURN = 0.0042;
/** Radians the camera turns per CSS pixel of touch drag. */
const TOUCH_TURN = 0.0065;
/** Radians a second the camera turns with a gamepad's right stick fully pushed. */
const PAD_TURN = 2.8;

/** What a captured pointer is doing. */
type PointerRole = 'stick' | 'look' | 'jump' | 'dash' | 'fire' | 'zoom';

/** One captured pointer: its role and where it last was. */
interface Held {
  role: PointerRole;
  x: number;
  y: number;
  /** How far it has moved since it landed, and when it landed, which tell a click from a drag. */
  moved: number;
  since: number;
}

/** How far a mouse may move, in pixels, and how long it may stay down, in milliseconds, and still be a click. */
const CLICK_MOVE = 7;
const CLICK_MS = 400;

/**
 * Brings a stick's raw position out of its dead zone, keeping its direction and scaling the rest
 * of its travel to the full range.
 *
 * @param x The raw x, from -1 to 1.
 * @param y The raw y, from -1 to 1.
 * @param out Where to write the result, `[x, y]` with a length from 0 to 1.
 */
function radialDeadZone(x: number, y: number, out: [number, number]): void {
  const length = Math.hypot(x, y);
  if (length <= DEAD_ZONE) {
    out[0] = 0;
    out[1] = 0;
    return;
  }
  const scaled = Math.min(1, (length - DEAD_ZONE) / (1 - DEAD_ZONE));
  out[0] = (x / length) * scaled;
  out[1] = (y / length) * scaled;
}

/** The player's controls, read by the loop once a frame. */
export class Controls {
  /** Where the stick points: x to the right, y forward, with a length from 0 to 1. */
  moveX = 0;
  moveY = 0;
  /** Whether the jump button is held. */
  jumpHeld = false;
  /** How much a drag turns the view, less when zoomed in. */
  sensitivity = 1;
  /** Whether the game has an action to fire. */
  private armed = false;
  /** Whether the player moves, and whether the view is flat. */
  private moves = true;
  private flat = false;
  /** Whether Space jumps; where it does not, it fires. */
  private jumps = true;
  private firePressed = false;
  private reloadPressed = false;
  /** Whether the mouse's button, the right button, or a trigger is down. */
  private mouseFire = false;
  private mouseZoom = false;
  private padFire = false;
  private padZoom = false;
  private padReload = false;
  private readonly jumpButton: HTMLElement;
  private readonly dashButton: HTMLElement;
  private readonly fireButton: HTMLElement;
  private readonly zoomButton: HTMLElement;
  private readonly surface: HTMLElement;

  /** Camera turn gathered since the last {@link Controls.takeTurn}, in radians. */
  private turnYaw = 0;
  private turnPitch = 0;
  /** Presses gathered since the last read. */
  private jumpPressed = false;
  private jumpReleased = false;
  private dashPressed = false;
  /** The keys held, by `code`. */
  private readonly keys = new Set<string>();
  /** The captured pointers, by id. */
  private readonly pointers = new Map<number, Held>();
  /** The touch joystick's center and current offset, in CSS pixels. */
  private stickX = 0;
  private stickY = 0;
  private stickDX = 0;
  private stickDY = 0;
  /** Whether a gamepad has connected, which starts the polling. */
  private padSeen = false;
  /** The gamepad's buttons as last polled, to find presses. */
  private padJump = false;
  private padDash = false;
  /** The screen's width, read when it changes, to split the touch halves. */
  private width = window.innerWidth;
  /** Scratch for {@link radialDeadZone}. */
  private readonly stick: [number, number] = [0, 0];
  /** The touch controls' layer. */
  private readonly touchLayer: HTMLElement;
  /** The joystick's ring and knob. */
  private readonly stickBase: HTMLElement;
  private readonly stickKnob: HTMLElement;
  /** Called once, at the player's first input. */
  private onFirst: (() => void) | null;

  /**
   * Listens to the page's input.
   *
   * @param surface The element the game draws on, which takes mouse and touch drags.
   * @param onFirstInput Called once, the first time the player does anything.
   */
  constructor(surface: HTMLElement, onFirstInput: () => void) {
    this.onFirst = onFirstInput;
    this.surface = surface;
    this.touchLayer = document.createElement('div');
    this.touchLayer.className = 'touch';
    this.stickBase = document.createElement('div');
    this.stickBase.className = 'stick';
    this.stickKnob = document.createElement('div');
    this.stickKnob.className = 'knob';
    this.stickBase.append(this.stickKnob);
    const jump = this.button('Jump', 'jump');
    const dash = this.button('Dash', 'dash');
    this.jumpButton = jump;
    this.dashButton = dash;
    this.fireButton = this.button('Fire', 'fire');
    this.zoomButton = this.button('Zoom', 'zoom');
    this.fireButton.hidden = true;
    this.zoomButton.hidden = true;
    this.touchLayer.append(this.stickBase, dash, jump, this.zoomButton, this.fireButton);
    document.body.append(this.touchLayer);
    if (window.matchMedia('(pointer: coarse)').matches) {
      this.showTouch();
    }

    window.addEventListener('keydown', (event) => {
      this.key(event, true);
    });
    window.addEventListener('keyup', (event) => {
      this.key(event, false);
    });
    window.addEventListener('blur', () => {
      this.clear();
    });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        this.clear();
      }
    });
    window.addEventListener('resize', () => {
      this.width = window.innerWidth;
    });
    window.addEventListener('gamepadconnected', () => {
      this.padSeen = true;
    });
    document.addEventListener('mousemove', (event) => {
      if (document.pointerLockElement === surface) {
        this.look(event.movementX, event.movementY, MOUSE_TURN * 0.6);
      }
    });
    window.addEventListener('mouseup', (event) => {
      if (event.button === 2) {
        this.mouseZoom = false;
      } else {
        this.mouseFire = false;
      }
    });
    surface.addEventListener('pointerup', (event) => {
      const held = this.pointers.get(event.pointerId);
      // Without the lock, a click that did not drag fires.
      if (
        this.armed &&
        !this.flat &&
        event.pointerType === 'mouse' &&
        event.button === 0 &&
        document.pointerLockElement !== surface &&
        held !== undefined &&
        held.moved < CLICK_MOVE &&
        performance.now() - held.since < CLICK_MS
      ) {
        this.firePressed = true;
      }
    });
    surface.addEventListener('contextmenu', (event) => {
      event.preventDefault();
    });
    surface.addEventListener('pointerdown', (event) => {
      this.surfaceDown(surface, event);
    });
    surface.addEventListener('pointermove', (event) => {
      this.surfaceMove(event);
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
      surface.addEventListener(type, (event) => {
        this.release(event.pointerId);
      });
    }
  }

  /**
   * Writes the touch buttons' words.
   *
   * @param words The words for Fire, Jump, Dash, and Zoom.
   */
  label(words: { fireText: string; jumpText: string; dashText: string; zoomText: string }): void {
    for (const [button, word] of [
      [this.fireButton, words.fireText],
      [this.jumpButton, words.jumpText],
      [this.dashButton, words.dashText],
      [this.zoomButton, words.zoomText],
    ] as const) {
      button.textContent = word;
      button.setAttribute('aria-label', word);
    }
  }

  /**
   * Builds a touch button that holds its role while pressed.
   *
   * @param label The word on the button.
   * @param role What it presses.
   * @returns The button.
   */
  private button(label: string, role: 'jump' | 'dash' | 'fire' | 'zoom'): HTMLElement {
    const element = document.createElement('div');
    element.className = `pad ${role}`;
    element.textContent = label;
    element.setAttribute('role', 'button');
    element.setAttribute('aria-label', label);
    element.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      element.setPointerCapture(event.pointerId);
      this.pointers.set(event.pointerId, { role, x: event.clientX, y: event.clientY, moved: 0, since: performance.now() });
      element.classList.add('down');
      if (role === 'jump') {
        this.jumpPressed = true;
        this.jumpHeld = true;
      } else if (role === 'dash') {
        this.dashPressed = true;
      } else if (role === 'fire') {
        this.firePressed = true;
      }
      this.first();
    });
    // A thumb on Fire or Zoom aims by dragging from there.
    if (role === 'fire' || role === 'zoom') {
      element.addEventListener('pointermove', (event) => {
        const held = this.pointers.get(event.pointerId);
        if (held !== undefined) {
          this.look(event.clientX - held.x, event.clientY - held.y, TOUCH_TURN);
          held.x = event.clientX;
          held.y = event.clientY;
        }
      });
    }
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
      element.addEventListener(type, (event) => {
        element.classList.remove('down');
        this.release(event.pointerId);
      });
    }
    return element;
  }

  /**
   * Gives the controls the game's action, or takes it away.
   *
   * @param armed Whether there is an action.
   * @param zooms Whether it has a zoom.
   */
  arm(armed: boolean, zooms: boolean): void {
    this.armed = armed;
    this.fireButton.hidden = !armed;
    this.zoomButton.hidden = !armed || !zooms;
    this.touchLayer.classList.toggle('armed', armed);
    if (!armed && document.pointerLockElement !== null) {
      document.exitPointerLock();
    }
  }

  /**
   * Fits the controls to how the game is played.
   *
   * @param moves Whether the player moves by the stick.
   * @param flat Whether the view is flat, so no drag turns it.
   * @param jumps Whether Jump does anything.
   * @param dashes Whether Dash does anything.
   */
  shape(moves: boolean, flat: boolean, jumps: boolean, dashes: boolean): void {
    this.moves = moves;
    this.flat = flat;
    this.jumps = jumps;
    this.jumpButton.hidden = !jumps;
    this.dashButton.hidden = !dashes;
    if (flat && document.pointerLockElement !== null) {
      document.exitPointerLock();
    }
  }

  /** The keys held, by `code`. */
  get down(): ReadonlySet<string> {
    return this.keys;
  }

  /** Whether the fire button is held. */
  get fireHeld(): boolean {
    return this.armed && (this.mouseFire || this.padFire || this.keys.has('KeyF') || this.keys.has('Enter') || (!this.jumps && this.keys.has('Space')) || this.holding('fire'));
  }

  /** Whether zoom is held. */
  get zoomHeld(): boolean {
    return this.armed && (this.mouseZoom || this.padZoom || this.keys.has('KeyZ') || this.holding('zoom'));
  }

  /** Takes a press of fire since the last read. */
  takeFire(): boolean {
    const pressed = this.firePressed;
    this.firePressed = false;
    return pressed && this.armed;
  }

  /** Takes a press of reload since the last read. */
  takeReload(): boolean {
    const pressed = this.reloadPressed;
    this.reloadPressed = false;
    return pressed && this.armed;
  }

  /** Turns the view by a drag. */
  private look(dx: number, dy: number, turn: number): void {
    this.turnYaw -= dx * turn * this.sensitivity;
    this.turnPitch += dy * turn * this.sensitivity;
  }

  /** Shows the touch controls. */
  private showTouch(): void {
    this.touchLayer.classList.add('on');
  }

  /** Reports the player's first input, once. */
  private first(): void {
    if (this.onFirst !== null) {
      const notify = this.onFirst;
      this.onFirst = null;
      notify();
    }
  }

  /**
   * Takes a key going down or up.
   *
   * @param event The key event.
   * @param down Whether the key went down.
   */
  private key(event: KeyboardEvent, down: boolean): void {
    const code = event.code;
    if (code === 'Space') {
      event.preventDefault();
      if (down && !event.repeat) {
        this.firePressed ||= !this.jumps;
        this.jumpPressed = true;
        this.jumpHeld = true;
      } else if (!down) {
        this.jumpHeld = false;
        this.jumpReleased = true;
      }
    } else if (code === 'ShiftLeft' || code === 'ShiftRight') {
      if (down && !event.repeat) {
        this.dashPressed = true;
      }
    } else if ((code === 'KeyF' || code === 'Enter') && down && !event.repeat) {
      this.firePressed = true;
    } else if (code === 'KeyR' && down && !event.repeat) {
      this.reloadPressed = true;
    } else if (code.startsWith('Arrow') || code === 'AltLeft' || code === 'AltRight') {
      // Arrows would scroll a page around the frame, and Alt would open a window menu.
      event.preventDefault();
    }
    if (down) {
      this.keys.add(code);
      this.first();
    } else {
      this.keys.delete(code);
    }
  }

  /**
   * Takes a pointer landing on the drawing surface: a mouse or the right half's touch turns the
   * camera, the left half's touch starts the joystick there.
   *
   * @param surface The drawing surface, which captures the pointer.
   * @param event The pointer event.
   */
  private surfaceDown(surface: HTMLElement, event: PointerEvent): void {
    let role: PointerRole = 'look';
    if (event.pointerType === 'touch') {
      this.showTouch();
      if (this.moves && event.clientX < this.width / 2 && !this.holding('stick')) {
        role = 'stick';
        this.stickX = event.clientX;
        this.stickY = event.clientY;
        this.stickDX = 0;
        this.stickDY = 0;
        this.stickBase.style.transform = `translate(${event.clientX}px, ${event.clientY}px)`;
        this.stickKnob.style.transform = 'translate(0px, 0px)';
        this.stickBase.classList.add('on');
      }
    }
    if (this.armed && this.flat && role !== 'stick' && event.button !== 2) {
      // Seen flat, a press on the picture is the action itself, aimed where it lands.
      role = 'fire';
      this.firePressed = true;
    } else if (this.armed && event.pointerType === 'mouse') {
      if (event.button === 2) {
        this.mouseZoom = true;
      } else if (document.pointerLockElement === surface) {
        this.firePressed = true;
        this.mouseFire = true;
      } else {
        this.lock();
      }
    }
    try {
      surface.setPointerCapture(event.pointerId);
    } catch {
      // A pointer the lock holds cannot be captured as well, and needs no capture.
    }
    this.pointers.set(event.pointerId, { role, x: event.clientX, y: event.clientY, moved: 0, since: performance.now() });
    this.first();
  }

  /**
   * Takes a captured pointer moving: the joystick follows the thumb, a look drag turns the camera.
   *
   * @param event The pointer event.
   */
  private surfaceMove(event: PointerEvent): void {
    const held = this.pointers.get(event.pointerId);
    if (held === undefined) {
      return;
    }
    if (document.pointerLockElement === this.surface) {
      return;
    }
    held.moved += Math.hypot(event.clientX - held.x, event.clientY - held.y);
    if (held.role === 'stick') {
      let dx = event.clientX - this.stickX;
      let dy = event.clientY - this.stickY;
      const length = Math.hypot(dx, dy);
      if (length > STICK_RADIUS) {
        dx *= STICK_RADIUS / length;
        dy *= STICK_RADIUS / length;
      }
      this.stickDX = dx;
      this.stickDY = dy;
      this.stickKnob.style.transform = `translate(${dx}px, ${dy}px)`;
    } else if (held.role === 'look') {
      this.look(event.clientX - held.x, event.clientY - held.y, event.pointerType === 'touch' ? TOUCH_TURN : MOUSE_TURN);
    }
    held.x = event.clientX;
    held.y = event.clientY;
  }

  /** Asks for the pointer, which a frame may refuse; the drag keeps looking then. */
  private lock(): void {
    try {
      // Newer engines answer with a promise, which rejects where the lock is refused.
      const asked: unknown = this.surface.requestPointerLock();
      if (asked instanceof Promise) {
        asked.catch(() => undefined);
      }
    } catch {
      // No pointer lock here.
    }
  }

  /**
   * Whether a pointer holds a role.
   *
   * @param role The role.
   * @returns `true` when a captured pointer is doing it.
   */
  private holding(role: PointerRole): boolean {
    for (const held of this.pointers.values()) {
      if (held.role === role) {
        return true;
      }
    }
    return false;
  }

  /**
   * Lets go of whatever a pointer held.
   *
   * @param id The pointer's id.
   */
  private release(id: number): void {
    const held = this.pointers.get(id);
    if (held === undefined) {
      return;
    }
    this.pointers.delete(id);
    if (held.role === 'stick') {
      this.stickDX = 0;
      this.stickDY = 0;
      this.stickBase.classList.remove('on');
    } else if (held.role === 'jump' && !this.holding('jump')) {
      this.jumpHeld = false;
      this.jumpReleased = true;
    }
  }

  /** Lets go of everything: keys, pointers, and buttons, and forgets presses and turns not yet read. */
  clear(): void {
    this.keys.clear();
    this.jumpPressed = false;
    this.dashPressed = false;
    this.firePressed = false;
    this.reloadPressed = false;
    this.mouseFire = false;
    this.mouseZoom = false;
    this.turnYaw = 0;
    this.turnPitch = 0;
    for (const id of this.pointers.keys()) {
      this.release(id);
    }
    for (const element of this.touchLayer.querySelectorAll('.down')) {
      element.classList.remove('down');
    }
    if (this.jumpHeld) {
      this.jumpHeld = false;
      this.jumpReleased = true;
    }
    this.moveX = 0;
    this.moveY = 0;
  }

  /**
   * Reads every device into the stick, the look, and the buttons, once a frame.
   *
   * @param dt Seconds since the last frame, for the gamepad's camera turn.
   */
  poll(dt: number): void {
    const keys = this.keys;
    let x = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
    let y = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
    if (x !== 0 || y !== 0) {
      const scale = (keys.has('AltLeft') || keys.has('AltRight') ? 0.5 : 1) / Math.hypot(x, y);
      x *= scale;
      y *= scale;
    }
    if (this.stickDX !== 0 || this.stickDY !== 0) {
      radialDeadZone(this.stickDX / STICK_RADIUS, -this.stickDY / STICK_RADIUS, this.stick);
      x += this.stick[0];
      y += this.stick[1];
    }
    if (this.padSeen) {
      this.pollPad(dt);
      x += this.stick[0];
      y += this.stick[1];
    }
    const length = Math.hypot(x, y);
    const scale = length > 1 ? 1 / length : 1;
    this.moveX = x * scale;
    this.moveY = y * scale;
  }

  /**
   * Reads the first connected gamepad: its left stick into {@link Controls.stick}, its right
   * stick into the camera turn, and its buttons into presses.
   *
   * @param dt Seconds since the last frame.
   */
  private pollPad(dt: number): void {
    this.stick[0] = 0;
    this.stick[1] = 0;
    for (const pad of navigator.getGamepads()) {
      if (!pad?.connected) {
        continue;
      }
      const axes = pad.axes;
      radialDeadZone(axes[2] ?? 0, axes[3] ?? 0, this.stick);
      this.turnYaw -= this.stick[0] * PAD_TURN * dt;
      this.turnPitch += this.stick[1] * PAD_TURN * 0.6 * dt;
      radialDeadZone(axes[0] ?? 0, -(axes[1] ?? 0), this.stick);
      const jump = pad.buttons[0]?.pressed ?? false;
      const dash = (pad.buttons[1]?.pressed ?? false) || (pad.buttons[2]?.pressed ?? false);
      const fire = pad.buttons[7]?.pressed ?? false;
      const reload = pad.buttons[3]?.pressed ?? false;
      this.padZoom = pad.buttons[6]?.pressed ?? false;
      if (fire && !this.padFire) {
        this.firePressed = true;
        this.first();
      }
      if (reload && !this.padReload) {
        this.reloadPressed = true;
      }
      this.padFire = fire;
      this.padReload = reload;
      if (jump && !this.padJump) {
        this.jumpPressed = true;
        this.jumpHeld = true;
        this.first();
      } else if (!jump && this.padJump && !this.holding('jump') && !this.keys.has('Space')) {
        this.jumpHeld = false;
        this.jumpReleased = true;
      }
      if (dash && !this.padDash) {
        this.dashPressed = true;
        this.first();
      }
      if (this.stick[0] !== 0 || this.stick[1] !== 0) {
        this.first();
      }
      this.padJump = jump;
      this.padDash = dash;
      return;
    }
  }

  /**
   * Takes the camera turn gathered since the last call.
   *
   * @param out Where to write `[yaw, pitch]` in radians.
   */
  takeTurn(out: [number, number]): void {
    out[0] = this.turnYaw;
    out[1] = this.turnPitch;
    this.turnYaw = 0;
    this.turnPitch = 0;
  }

  /**
   * Takes a jump press gathered since the last call.
   *
   * @returns Whether jump was pressed.
   */
  takeJump(): boolean {
    const pressed = this.jumpPressed;
    this.jumpPressed = false;
    return pressed;
  }

  /**
   * Takes a jump release gathered since the last call.
   *
   * @returns Whether jump was let go.
   */
  takeJumpRelease(): boolean {
    const released = this.jumpReleased;
    this.jumpReleased = false;
    return released;
  }

  /**
   * Takes a dash press gathered since the last call.
   *
   * @returns Whether dash was pressed.
   */
  takeDash(): boolean {
    const pressed = this.dashPressed;
    this.dashPressed = false;
    return pressed;
  }
}
