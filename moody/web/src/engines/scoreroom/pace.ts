/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Keeps a picture on the stage from costing the music its steadiness.
 *
 * The page and the music share one machine, and a browser without a graphics card draws on the same
 * cores the music is made on. The stage cannot see what a page costs, but it sees the music: where
 * its second falls behind the clock on the wall, sound is being lost. {@link Pacer} then has the page
 * drawn on every second of the screen's frames, then every third and fourth, and tries one step back
 * up after the music has kept time for a while, once. In the page, {@link paced} stands between its
 * scripts and the browser's frames, so a page need not know of it; what moves by CSS alone is not
 * held.
 * @module
 */

/** How long the music is watched before it is judged, in milliseconds, and how much of that it has to have run. */
const WATCH_MS = 1500;
const KEPT = 0.96;
/** What is not counted: the start of playing, and gaps in which the page was not drawn at all. */
const SETTLE_MS = 700;
const GAP_MS = 1000;
/** The longest step between two frames that is no seek, in seconds; the clock steps back a little where it ran ahead of sound that was lost. */
const STEP_SEC = 0.5;
/** The fewest frames a page is left: every fourth. */
const MOST = 4;
/** How many times in a row the music has to have kept time before a page is given frames back. */
const CALM = 8;

/** Judges, from where the music stands at each frame, how many of the screen's frames a page is given. */
export class Pacer {
  /** The page is drawn on every one of this many frames. */
  every = 1;
  private from: { at: number; now: number } | null = null;
  private last: { at: number; now: number } | null = null;
  private calm = 0;
  private triedBack = false;

  /**
   * @param playing Whether the music runs.
   * @param at Its second.
   * @param now The time, in milliseconds.
   * @returns Whether {@link every} changed.
   */
  frame(playing: boolean, at: number, now: number): boolean {
    const { from, last } = this;
    if (!playing) {
      this.from = null;
      this.last = null;
      return false;
    }
    this.last = { at, now };
    if (from === null || last === null) {
      this.from = { at, now: now + SETTLE_MS };
      return false;
    }
    if (now < from.now || now - last.now > GAP_MS || Math.abs(at - last.at) > STEP_SEC) {
      this.from = { at, now: Math.max(now, from.now) };
      return false;
    }
    if (now - from.now < WATCH_MS) {
      return false;
    }
    this.from = { at, now };
    const kept = ((at - from.at) * 1000) / (now - from.now) >= KEPT;
    const was = this.every;
    this.calm = kept ? this.calm + 1 : 0;
    if (!kept) {
      this.every = Math.min(MOST, this.every + 1);
    } else if (this.calm >= CALM && this.every > 1 && !this.triedBack) {
      this.triedBack = true;
      this.every -= 1;
    }
    return this.every !== was;
  }
}

/** The browser's frames, as a page asks for them. */
export interface Frames {
  request: (run: (now: number) => void) => number;
  cancel: (id: number) => void;
}

/**
 * Stands between a page and the browser's frames.
 *
 * @param request Asks the browser for its next frame.
 * @returns What the page asks instead, and `every`, which sets that it is given one of so many frames.
 */
export function paced(request: (run: (now: number) => void) => unknown): Frames & { every: (frames: number) => void } {
  let every = 1;
  let count = 0;
  let next = 1;
  let asked = false;
  let drawing = false;
  let waiting = new Map<number, (now: number) => void>();
  const gone = new Set<number>();
  const ask = (): void => {
    if (!asked && waiting.size > 0) {
      asked = true;
      request(turn);
    }
  };
  const turn = (now: number): void => {
    asked = false;
    count += 1;
    if (count % every === 0) {
      const due = waiting;
      waiting = new Map();
      drawing = true;
      for (const [id, run] of due) {
        // One may have been called off by another that ran in this same frame.
        if (!gone.delete(id)) {
          try {
            run(now);
          } catch (failure) {
            // As the browser has it: one that fails is told of, and the others run.
            queueMicrotask(() => {
              throw failure;
            });
          }
        }
      }
      drawing = false;
      gone.clear();
    }
    ask();
  };
  return {
    request: (run) => {
      const id = next;
      next += 1;
      waiting.set(id, run);
      ask();
      return id;
    },
    cancel: (id) => {
      if (!waiting.delete(id) && drawing) {
        gone.add(id);
      }
    },
    every: (frames) => {
      every = Math.max(1, Math.round(frames));
    },
  };
}
