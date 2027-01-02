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
  /** The seconds after which it starts over, where it does. */
  readonly round?: number | undefined;
  /** Whether it is the page's own and runs on when the scene is closed. */
  readonly shared?: boolean;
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
 * element's own by a tenth of the difference a reading. A difference over 80 ms is a seek. It
 * counts as playing once the browser has let it, so that a button that plays or stops does not take
 * the click it was started by for one that stops it.
 *
 * @param element The element.
 * @param context The context it is heard through, where its sound is tapped, or `null`.
 * @returns The clock.
 */
export function elementClock(element: HTMLMediaElement, context: AudioContext | null): Clock {
  let anchor = { second: 0, at: 0 };
  const late = (): number => (context === null ? 0 : outputLatency(context));
  let asked = 0;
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
      return asked === 0 && !element.paused && !element.ended;
    },
    get round() {
      return element.loop ? element.duration : undefined;
    },
    play: async () => {
      asked += 1;
      try {
        // Both are asked for while the browser still takes this for the person's own doing.
        const [wakes] = await Promise.all([context === null || woken(context), element.play()]);
        return wakes;
      } catch (error) {
        if (error instanceof DOMException && (error.name === 'NotAllowedError' || error.name === 'AbortError')) {
          return false;
        }
        throw error;
      } finally {
        asked -= 1;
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
    ...(loop ? { round: buffer.duration } : {}),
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
 * @param seconds Where it ends, or `Infinity`.
 * @param loop Whether it starts over there, and does not stop.
 * @returns The clock.
 */
export function silentClock(seconds: number, loop = false): Clock {
  const round = loop && seconds < Infinity ? seconds : undefined;
  let from = 0;
  let started: number | null = null;
  const now = (): number => {
    const second = started === null ? from : from + performance.now() / 1000 - started;
    return round === undefined ? Math.min(seconds, second) : second % round;
  };
  return {
    now,
    get playing() {
      return started !== null && now() < seconds;
    },
    round,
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
    shared: true,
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

/** How far a stem may be from its mix before it is moved back to it, in seconds. */
const APART_SEC = 0.05;
/** How long a moved stem is left to settle, in seconds. */
const SETTLE_SEC = 1;

/**
 * Runs the stems of a live sound beside it.
 *
 * They are started in the same turn, and one that is found apart from the mix while both play, as
 * elements that load each for itself come to be, is moved to it.
 *
 * @param lead The mix's clock, which is the one that is read.
 * @param stems Theirs.
 * @returns The clock of all of them, and what brings them together, to be called on every frame.
 */
export function together(lead: Clock, stems: readonly Clock[]): { readonly clock: Clock; readonly align: () => void } {
  const moved = new Map<Clock, number>();
  const clock: Clock = {
    now: () => lead.now(),
    get playing() {
      return lead.playing;
    },
    get round() {
      return lead.round;
    },
    shared: lead.shared ?? false,
    play: async () => {
      for (const stem of lead.playing ? [] : stems) {
        stem.seek(lead.now());
      }
      const [started] = await Promise.all([lead.play(), ...stems.map((stem) => stem.play())]);
      return started;
    },
    pause: () => {
      for (const one of [lead, ...stems]) {
        one.pause();
      }
    },
    seek: (second) => {
      for (const one of [lead, ...stems]) {
        one.seek(second);
      }
    },
  };
  const align = (): void => {
    const at = performance.now() / 1000;
    for (const stem of stems) {
      if (lead.playing && stem.playing && Math.abs(stem.now() - lead.now()) > APART_SEC && at - (moved.get(stem) ?? -Infinity) > SETTLE_SEC) {
        moved.set(stem, at);
        stem.seek(lead.now());
      }
    }
  };
  return { clock, align };
}

/** What a browser takes for the person's own doing, whether by mouse, finger, or key: a finger that goes down may still scroll, and is none. */
const GESTURES = ['click', 'touchend', 'keydown'] as const;

/**
 * Tries something on each of the person's clicks, taps, and keys, within it, until it works.
 *
 * @param attempt What to try.
 * @param end Stops waiting.
 */
export function onGesture(attempt: () => Promise<boolean>, end: AbortSignal): void {
  const stop = (): void => {
    for (const gesture of GESTURES) {
      removeEventListener(gesture, turn, true);
    }
  };
  const turn = (): void => {
    void attempt().then((done) => {
      if (done) {
        stop();
      }
    });
  };
  for (const gesture of GESTURES) {
    addEventListener(gesture, turn, { capture: true, signal: end });
  }
}
