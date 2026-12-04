/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The balance counting up after a payment, shared by every place that shows it.
 *
 * The celebration starts one count ({@link countUp}) and the sidebar's balance and the
 * celebration's card both read it ({@link useCountedCredits}), so the two numbers rise together
 * and land on the same figure. The count lives in a small store outside React, read with
 * `useSyncExternalStore`, so only the components that show the number draw again on each frame,
 * not the studio around them. The number eases out (fast at first, settling on the new balance),
 * and once it lands the store forgets it, which leaves every place on the account's own balance.
 * @module
 */
import { useSyncExternalStore } from 'react';

/** How long a count takes, in milliseconds. */
export const COUNT_MS = 1600;

/** The number shown while a count runs, or `null` while none does. */
let shown: number | null = null;

/** The components showing the number, told when it changes. */
const listeners = new Set<() => void>();

/** The frame the running count waits on, or `null` while none runs. */
let frame: number | null = null;

/** Tells every listener the number changed. */
function notify(): void {
  for (const listener of listeners) {
    listener();
  }
}

/**
 * Counts the balance up from one number to another, replacing any count under way.
 *
 * @param from The balance before.
 * @param to The balance after.
 * @param onDone Called once the count lands.
 */
export function countUp(from: number, to: number, onDone?: () => void): void {
  if (frame !== null) {
    window.cancelAnimationFrame(frame);
  }
  const started = performance.now();
  const step = (now: number): void => {
    const progress = Math.min(1, (now - started) / COUNT_MS);
    const eased = 1 - (1 - progress) ** 3;
    shown = progress >= 1 ? null : from + (to - from) * eased;
    notify();
    if (progress < 1) {
      frame = window.requestAnimationFrame(step);
    } else {
      frame = null;
      onDone?.();
    }
  };
  shown = from;
  notify();
  frame = window.requestAnimationFrame(step);
}

/**
 * Subscribes to the count.
 *
 * @param listener Told when the number changes.
 * @returns The unsubscribe.
 */
function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/**
 * Reads the balance while it counts up.
 *
 * @returns The number to show in place of the balance, or `null` while no count runs.
 */
export function useCountedCredits(): number | null {
  return useSyncExternalStore(
    subscribe,
    () => shown,
    () => null,
  );
}
