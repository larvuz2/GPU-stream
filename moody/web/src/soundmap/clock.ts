/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one clock a picture follows: where the sound that is heard now stands, in seconds.
 * @module
 */
import { outputLatency } from './ear';

/** Where a sound stands, and what moves it. */
export interface Clock {
  /** The second heard now. */
  now(): number;
  /** Whether it runs. */
  readonly playing: boolean;
  /**
   * Starts it.
   *
   * @returns Whether it started; `false` where the browser waits for the person's first click.
   */
  play(): Promise<boolean>;
  /** Stops it where it is. */
  pause(): void;
  /** Moves it. */
  seek(second: number): void;
}

/** How far a player's own time may be from what was worked out before it is believed at once, in seconds. */
const JUMP_SEC = 0.08;
/** The share of a smaller difference that is made up each time the clock is read. */
const PULL = 0.1;

/** How long a context may take to start before it is taken to be held back, in milliseconds. */
const WAKE_MS = 300;

/**
 * Starts a context, which one the browser holds back answers only after the person's click.
 *
 * @param context The context.
 * @returns Whether it runs.
 */
async function woken(context: AudioContext): Promise<boolean> {
  await Promise.race([
    context.resume(),
    new Promise((resolve) => {
      setTimeout(resolve, WAKE_MS);
    }),
  ]);
  return context.state === 'running';
}

/**
 * Follows an audio or video element.
 *
 * Browsers move an element's `currentTime` in steps of up to 40 ms, which a picture would show as a
 * stutter, so the time runs on by the system's clock between steps and is pulled toward the
 * element's own by a tenth of the difference a reading. A difference over 80 ms is a seek.
 *
 * @param element The element.
 * @param context The context it is heard through, where its sound is tapped, or `null`.
 * @returns The clock.
 */
export function elementClock(element: HTMLMediaElement, context: AudioContext | null): Clock {
  let anchor = { second: 0, at: 0 };
  const late = (): number => (context === null ? 0 : outputLatency(context));
  return {
    now: () => {
      const at = performance.now() / 1000;
      const told = element.currentTime;
      if (element.paused || element.seeking || element.readyState < 3) {
        anchor = { second: told, at };
        return told;
      }
      const worked = anchor.second + (at - anchor.at) * element.playbackRate;
      const off = told - worked;
      anchor = { second: Math.abs(off) > JUMP_SEC ? told : worked + off * PULL, at };
      return Math.max(0, anchor.second - late() * element.playbackRate);
    },
    get playing() {
      return !element.paused && !element.ended;
    },
    play: async () => {
      try {
        await element.play();
        return context === null || (await woken(context));
      } catch (error) {
        if (error instanceof DOMException && (error.name === 'NotAllowedError' || error.name === 'AbortError')) {
          return false;
        }
        throw error;
      }
    },
    pause: () => {
      element.pause();
    },
    seek: (second) => {
      element.currentTime = second;
      anchor = { second, at: performance.now() / 1000 };
    },
  };
}

/**
 * Plays a decoded sound, which is exact to the sample and can loop without a gap.
 *
 * @param context The context it plays in.
 * @param buffer The sound.
 * @param output Where it goes.
 * @param loop Whether it starts over at its end.
 * @returns The clock.
 */
export function bufferClock(context: AudioContext, buffer: AudioBuffer, output: AudioNode, loop: boolean): Clock {
  let source: AudioBufferSourceNode | null = null;
  let started = 0;
  let from = 0;
  const stop = (): void => {
    source?.stop();
    source?.disconnect();
    source = null;
  };
  const start = (): void => {
    stop();
    const node = new AudioBufferSourceNode(context, { buffer, loop });
    node.connect(output);
    node.start(0, from);
    started = context.currentTime;
    source = node;
  };
  const now = (): number => {
    if (source === null) {
      return from;
    }
    const second = Math.max(from, from + context.currentTime - started - outputLatency(context));
    return loop ? second % buffer.duration : Math.min(buffer.duration, second);
  };
  return {
    now,
    get playing() {
      return source !== null && context.state === 'running' && (loop || now() < buffer.duration);
    },
    play: () => {
      if (source === null || now() >= buffer.duration) {
        from = now() >= buffer.duration ? 0 : now();
        start();
      }
      return woken(context);
    },
    pause: () => {
      from = now();
      stop();
    },
    seek: (second) => {
      const runs = source !== null;
      from = Math.min(buffer.duration, Math.max(0, second));
      if (runs) {
        start();
      }
    },
  };
}

/**
 * Runs by the system's clock with no sound: for a picture drawn from a control track alone.
 *
 * @param seconds Where it stops, or `Infinity`.
 * @returns The clock.
 */
export function silentClock(seconds: number): Clock {
  let from = 0;
  let started: number | null = null;
  const now = (): number => Math.min(seconds, started === null ? from : from + performance.now() / 1000 - started);
  return {
    now,
    get playing() {
      return started !== null && now() < seconds;
    },
    play: () => {
      from = now() >= seconds ? 0 : now();
      started = performance.now() / 1000;
      return Promise.resolve(true);
    },
    pause: () => {
      from = now();
      started = null;
    },
    seek: (second) => {
      from = Math.max(0, second);
      started = started === null ? null : performance.now() / 1000;
    },
  };
}

/**
 * Follows what passes through a context now: the microphone, or a graph the page plays itself.
 *
 * @param context The context.
 * @returns The clock, whose seconds are the context's own and cannot be moved.
 */
export function contextClock(context: AudioContext): Clock {
  return {
    now: () => Math.max(0, context.currentTime - outputLatency(context)),
    get playing() {
      return context.state === 'running';
    },
    play: () => woken(context),
    pause: () => {
      void context.suspend();
    },
    seek: () => undefined,
  };
}

/** The gestures a browser lets sound start on. */
const GESTURES = ['pointerdown', 'keydown', 'touchend'] as const;

/**
 * Runs something once, on the person's first click, tap, or key.
 *
 * @param run What to run.
 */
export function onGesture(run: () => void): void {
  const once = (): void => {
    for (const gesture of GESTURES) {
      removeEventListener(gesture, once, true);
    }
    run();
  };
  for (const gesture of GESTURES) {
    addEventListener(gesture, once, true);
  }
}
