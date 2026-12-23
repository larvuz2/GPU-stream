/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Whether the person is at the open project: the page is in view and they used it lately.
 *
 * While both hold, the project is marked seen every {@link PRESENCE_EVERY_MS}, which is how the
 * control plane knows somebody is there; a tab left open on a desk stops counting after
 * {@link PRESENCE_WINDOW_MS}. Use is the pointer, a key, the wheel, or a finger. A `scroll` event
 * is not: the conversation scrolls itself to follow an answer being written, with nobody there.
 * The listeners are passive and only store the time. What happens inside an embedded frame (an
 * engine's stream) does not reach the page, and so does not count.
 *
 * The clock, the visibility, and the events come from a {@link PresenceHost}, so the rule runs
 * under Node with a clock a test moves (`presence.test.ts`).
 * @module
 */

/** How often the project is marked seen while the person is there. */
export const PRESENCE_EVERY_MS = 4 * 60_000;
/** How long after they last used the page the person still counts as there. */
export const PRESENCE_WINDOW_MS = 10 * 60_000;

/** The events that count as the person using the page. */
const USE_EVENTS = ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart', 'touchmove'] as const;

/** What the rule reads of the page it runs on. */
export interface PresenceHost {
  /** The time now, in milliseconds. */
  now: () => number;
  /** Whether the page is in view. */
  visible: () => boolean;
  /** What the person's events arrive at. */
  target: EventTarget;
  /** Runs something again and again, every so many milliseconds; answers with what ends it. */
  every: (ms: number, run: () => void) => () => void;
}

/** A presence being kept. */
export interface Presence {
  /** Whether the page is in view and was used lately. */
  here: () => boolean;
  /** Takes the listeners down and ends the marks. */
  stop: () => void;
}

/**
 * The page's own clock, visibility, and events.
 *
 * @returns The host over `window`.
 */
export function browserPresence(): PresenceHost {
  return {
    now: () => Date.now(),
    visible: () => document.visibilityState === 'visible',
    target: window,
    every: (ms, run) => {
      const interval = window.setInterval(run, ms);
      return () => {
        window.clearInterval(interval);
      };
    },
  };
}

/**
 * Follows the person's use of the page and reports while they are there.
 *
 * @param host The page.
 * @param report Marks the project seen.
 * @returns The presence.
 */
export function keepPresence(host: PresenceHost, report: () => void): Presence {
  let used = Number.NEGATIVE_INFINITY;
  const note = (): void => {
    used = host.now();
  };
  // Capture, so a part of the page that stops an event on its way up does not hide the person.
  const options = { capture: true, passive: true };
  for (const name of USE_EVENTS) {
    host.target.addEventListener(name, note, options);
  }
  const here = (): boolean => host.visible() && host.now() - used < PRESENCE_WINDOW_MS;
  const end = host.every(PRESENCE_EVERY_MS, () => {
    if (here()) {
      report();
    }
  });
  return {
    here,
    stop: () => {
      end();
      for (const name of USE_EVENTS) {
        host.target.removeEventListener(name, note, options);
      }
    },
  };
}
