/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The player's controls: keyboard, mouse, gamepad, and touch, gathered into one stick, one look,
 * and two buttons that the loop reads once a frame.
 *
 * - Keyboard: W A S D or the arrows move (a full push, so the character runs), Alt held walks,
 *   Space jumps, Shift dashes. Keys are read by their position (`code`), so every layout plays the
 *   same, and a held key's repeats are ignored.
 * - Mouse: a drag anywhere turns the camera.
 * - Gamepad (the standard mapping): the left stick moves, with how far it is pushed choosing walk
 *   or run, the right stick turns the camera, A jumps, B or X dashes. Gamepads are polled only
 *   once one has connected.
 * - Touch: a joystick appears where the left thumb lands on the left half of the screen, a drag
 *   on the right half turns the camera, and two buttons at the lower right jump and dash. The
 *   touch controls show on a touch screen, or from the first touch.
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
type PointerRole = 'stick' | 'look' | 'jump' | 'dash';

/** One captured pointer: its role and where it last was. */
interface Held {
  role: PointerRole;
  x: number;
  y: number;
}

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
    this.touchLayer = document.createElement('div');
    this.touchLayer.className = 'touch';
    this.stickBase = document.createElement('div');
    this.stickBase.className = 'stick';
    this.stickKnob = document.createElement('div');
    this.stickKnob.className = 'knob';
    this.stickBase.append(this.stickKnob);
    const jump = this.button('Jump', 'jump');
    const dash = this.button('Dash', 'dash');
    this.touchLayer.append(this.stickBase, dash, jump);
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
   * Builds a touch button that holds its role while pressed.
   *
   * @param label The word on the button.
   * @param role What it presses.
   * @returns The button.
   */
  private button(label: string, role: 'jump' | 'dash'): HTMLElement {
    const element = document.createElement('div');
    element.className = `pad ${role}`;
    element.textContent = label;
    element.setAttribute('role', 'button');
    element.setAttribute('aria-label', label);
    element.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      element.setPointerCapture(event.pointerId);
      this.pointers.set(event.pointerId, { role, x: event.clientX, y: event.clientY });
      element.classList.add('down');
      if (role === 'jump') {
        this.jumpPressed = true;
        this.jumpHeld = true;
      } else {
        this.dashPressed = true;
      }
      this.first();
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
      element.addEventListener(type, (event) => {
        element.classList.remove('down');
        this.release(event.pointerId);
      });
    }
    return element;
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
      if (event.clientX < this.width / 2 && !this.holding('stick')) {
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
    surface.setPointerCapture(event.pointerId);
    this.pointers.set(event.pointerId, { role, x: event.clientX, y: event.clientY });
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
      const turn = event.pointerType === 'touch' ? TOUCH_TURN : MOUSE_TURN;
      this.turnYaw -= (event.clientX - held.x) * turn;
      this.turnPitch += (event.clientY - held.y) * turn;
    }
    held.x = event.clientX;
    held.y = event.clientY;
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
