/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The time left on a promotion, counted against the control plane's clock.
 *
 * Under 72 hours it ticks each second as days, hours, minutes, and seconds in the readout's
 * monospaced digits; further off it says the day it ends ("Ends Dec 31"), since a ticking clock
 * days away says nothing a date does not. The time left is the promotion's `ends_at` less the
 * control plane's time now ({@link OffersState.serverNow}), never this device's clock alone, and
 * the end is the answer's, never a target worked out here. At zero it calls `onExpire` once, which
 * reads the offers again.
 *
 * The digits change every second, so they are hidden from screen readers and sit in no live
 * region; what is read instead is one sentence that holds still: when the offer ends, to the
 * minute. Nothing moves but the numbers, so reduced motion changes nothing.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { countdownParts, dayText, shortDateTime } from '../../lib/format';
import type { OffersState } from '../../lib/offers';

/** Below this much time left the countdown ticks, in milliseconds: 72 hours. */
const TICKING_MS = 72 * 3600 * 1000;

/** Props of {@link Countdown}. */
interface CountdownProps {
  /** When the promotion ends, as the offers state it. */
  endsAt: string;
  /** The control plane's time now. */
  serverNow: OffersState['serverNow'];
  /** Called once when the time runs out. */
  onExpire: () => void;
}

/**
 * Writes a part of the readout with its two digits.
 *
 * @param value The part.
 * @returns Text such as `05`.
 */
function twoDigits(value: number): string {
  return String(value).padStart(2, '0');
}

/**
 * Renders the time left.
 *
 * @param props The component's props.
 * @returns The countdown, or the day it ends.
 */
export function Countdown({ endsAt, serverNow, onExpire }: CountdownProps) {
  const end = Date.parse(endsAt);
  const [left, setLeft] = useState(() => end - serverNow());
  const expired = useRef(false);
  const ticking = left < TICKING_MS;

  useEffect(() => {
    expired.current = false;
    const update = (): void => {
      const now = end - serverNow();
      setLeft(now);
      if (now <= 0 && !expired.current) {
        expired.current = true;
        onExpire();
      }
    };
    // Far from the end, a minute's step is enough to notice the 72 hours begin.
    const timer = window.setInterval(update, ticking ? 1000 : 60_000);
    return () => {
      window.clearInterval(timer);
    };
  }, [end, serverNow, onExpire, ticking]);

  const spoken = `Ends ${shortDateTime(endsAt)}.`;
  if (!ticking) {
    return (
      <p className="offer-countdown offer-countdown-date">
        <span aria-hidden="true">Ends {dayText(endsAt)}</span>
        <span className="sr-only">{spoken}</span>
      </p>
    );
  }
  const { days, hours, minutes, seconds } = countdownParts(left);
  const parts: [string, string][] = [
    ...(days > 0 ? [[String(days), 'd'] satisfies [string, string]] : []),
    [twoDigits(hours), 'h'],
    [twoDigits(minutes), 'm'],
    [twoDigits(seconds), 's'],
  ];
  return (
    <p className="offer-countdown">
      <span className="offer-countdown-label" aria-hidden="true">
        Ends in
      </span>
      <span className="offer-countdown-digits" aria-hidden="true">
        {parts.map(([value, unit]) => (
          <span key={unit} className="offer-countdown-part">
            <span className="offer-countdown-value">{value}</span>
            <span className="offer-countdown-unit">{unit}</span>
          </span>
        ))}
      </span>
      <span className="sr-only">{spoken}</span>
    </p>
  );
}
