/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pointer as a game plays with it: where the mouse or finger is over the picture, taps,
 * drags, and swipes (a drag made quickly, which also says which way), one code path for both. Positions are fractions of the screen, `[0, 0]` its top left, so
 * a playtest can give the same ones; what lies under one is found in the world by the loop
 * (`main.ts`). Events are queued and read once a frame.
 * @module
 */

/** A screen position as fractions, `[x, y]`. */
export type Spot = [number, number];

/** Something the pointer did. */
export type PointerAct =
  | { kind: 'tap'; at: Spot }
  | { kind: 'grab'; at: Spot }
  | { kind: 'drop'; from: Spot; to: Spot }
  | { kind: 'swipe'; way: Way };

/** Which way a swipe or an arrow key points on the screen. */
export type Way = 'left' | 'right' | 'up' | 'down';

/** How far a press may move, in pixels, and still be a tap. */
const TAP_MOVE = 12;
/** How far a press moves, in pixels, at the least and how long it lasts at the most to be a swipe, in ms. */
const SWIPE_MOVE = 30;
const SWIPE_TIME = 800;

/** The pointer on the game's picture. */
export class Pointer {
  /** Where it last was. */
  at: Spot = [0.5, 0.5];
  /** Whether a button or finger is down on the picture. */
  down = false;
  /** Whether a mouse or finger has been seen, so an aim may follow it. */
  seen = false;
  private acts: PointerAct[] = [];
  private id: number | null = null;
  private from: Spot = [0, 0];
  private fromPixels: [number, number] = [0, 0];
  private dragging = false;
  private pressed = 0;

  /**
   * @param surface The canvas.
   */
  constructor(surface: HTMLElement) {
    const spot = (event: PointerEvent): Spot => [event.clientX / Math.max(1, window.innerWidth), event.clientY / Math.max(1, window.innerHeight)];
    surface.addEventListener('pointerdown', (event) => {
      this.at = spot(event);
      this.seen = true;
      if (this.id !== null || event.button > 0) {
        return;
      }
      this.id = event.pointerId;
      this.down = true;
      this.from = this.at;
      this.fromPixels = [event.clientX, event.clientY];
      this.dragging = false;
      this.pressed = event.timeStamp;
    });
    window.addEventListener('pointermove', (event) => {
      if (this.id !== null && event.pointerId !== this.id) {
        return;
      }
      this.at = spot(event);
      this.seen = true;
      if (this.id !== null && !this.dragging && Math.hypot(event.clientX - this.fromPixels[0], event.clientY - this.fromPixels[1]) > TAP_MOVE) {
        this.dragging = true;
        this.acts.push({ kind: 'grab', at: this.from });
      }
    });
    const up = (event: PointerEvent): void => {
      if (event.pointerId !== this.id) {
        return;
      }
      this.at = spot(event);
      this.id = null;
      this.down = false;
      this.acts.push(this.dragging ? { kind: 'drop', from: this.from, to: this.at } : { kind: 'tap', at: this.at });
      const dx = event.clientX - this.fromPixels[0];
      const dy = event.clientY - this.fromPixels[1];
      if (event.type === 'pointerup' && event.timeStamp - this.pressed <= SWIPE_TIME && Math.hypot(dx, dy) >= SWIPE_MOVE) {
        this.acts.push({ kind: 'swipe', way: Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : dy > 0 ? 'down' : 'up' });
      }
    };
    window.addEventListener('pointerup', up);
    window.addEventListener('pointercancel', up);
  }

  /**
   * Takes what the pointer did since the last call.
   *
   * @returns The acts, oldest first.
   */
  take(): PointerAct[] {
    return this.acts.splice(0);
  }

  /** Forgets a press under way and what was not yet read. */
  clear(): void {
    this.id = null;
    this.down = false;
    this.acts.length = 0;
  }
}
