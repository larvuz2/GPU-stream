/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The moment a component renders against, kept in state and moved on a timer.
 *
 * A render reads no clock of its own, so it gives the same page for the same state; the pricing
 * strategy's windows ("ends in 3 days") and the bounds its forms show ("not in the past") move on
 * as the timer ticks, which is often enough for windows counted in days and minutes.
 * @module
 */
import { useEffect, useState } from 'react';

/**
 * Returns the moment now, moved on every `everyMs`.
 *
 * @param everyMs How often it moves, in milliseconds.
 * @returns Milliseconds since the epoch.
 */
export function useNow(everyMs = 30_000): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => {
      setNow(Date.now());
    }, everyMs);
    return () => {
      window.clearInterval(timer);
    };
  }, [everyMs]);
  return now;
}
