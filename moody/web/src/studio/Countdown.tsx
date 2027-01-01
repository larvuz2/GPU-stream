/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The count over a question or card that goes ahead on its recommendation, and the line that shows
 * it ({@link Countdown}): under a question's options, beside the line that names the
 * recommendation, and on a card directly above the button it would press.
 *
 * The rule (when it counts, from when, what stops it, and what is sent) is `decide.ts`'s; this
 * module runs it on the page's clock and draws it. The line is the seconds left in words beside a
 * small dial whose shade sweeps round once over the whole window, the way a clock hand's shadow
 * would: a soft conic gradient with no hand of its own, in the agent's lavender, never a warning
 * color, and not a spinner, since it moves once and ends. With less motion asked for, the dial is
 * left out and the number alone counts. Once the person stops it, a quiet "Waiting for you" stands
 * in its place.
 *
 * Beside the count is a Wait button, which stops it for good on that question; so does anything
 * else the person does with it. The stop is kept in this browser under `remember`.
 *
 * The number on screen is hidden from assistive technology, which hears the time in a polite live
 * region that says it as the count starts and at ten seconds, and is emptied a moment after each
 * (`spokenText`), and "Waiting for you" once it is stopped.
 * @module
 */
import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { countdownText, decideWindow, secondsLeft, spokenText, WAITING_TEXT } from './decide';
import type { DraftStore } from './draft';
import { readPreference, useNow, writePreference } from './hooks';
import { useReducedMotion } from './ui/hooks';

/** How often the count is read while it runs, in milliseconds: often enough that each second shows on time. */
const TICK_MS = 250;

/** What the conversation tells a question or card about counting down. */
export interface DecideClock {
  /** When it was asked, as an ISO 8601 timestamp, which the count runs from. */
  at: string;
  /**
   * Whether the page may answer it now: it is the newest thing the person is asked, its turn has
   * ended, nothing answered it, and nothing the person sent is on its way.
   */
  armed: boolean;
  /**
   * How many times the person has acted on it: put a pointer down, pressed a key, or moved the
   * focus inside it. A change stops the count for good.
   */
  touches: number;
  /** What is being written in the composer beside it. Typing there stops the count for good as well. */
  draft: DraftStore;
  /** Reads the log afresh, settling once read, so the answer goes by the log as it is now. */
  confirm: () => Promise<void>;
  /** What the person's stop is kept under in this browser; where absent it lasts as long as the page. */
  remember?: string;
}

/** Where a count stands. */
type DecideView =
  | { phase: 'off' }
  | { phase: 'counting'; left: number; first: number; span: number; elapsed: number }
  | { phase: 'waiting' };

/**
 * Whether a stored value says a count was stopped.
 *
 * @param value The value.
 * @returns `true` for `true`.
 */
function isStopped(value: unknown): value is true {
  return value === true;
}

/**
 * Runs the count of a question or card and answers it for the person at zero.
 *
 * @param seconds The event's `decide_seconds`, or `null` for one that waits however long.
 * @param clock What the conversation says of it.
 * @param onDecide Sends what pressing the recommended answer, or the untouched card's button, sends.
 * @returns Where the count stands.
 */
function useDecide(seconds: number | null, clock: DecideClock, onDecide: () => void): DecideView & { wait: () => void } {
  const [shown] = useState(() => Date.now());
  const [touchedFirst] = useState(clock.touches);
  const [confirmed, setConfirmed] = useState(false);
  const asked = useRef(false);
  const sent = useRef(false);
  const { draft } = clock;
  const [typedFirst] = useState(draft.typed);
  // Whether, rather than how many times: the question renders again at the first letter alone.
  const typed = useSyncExternalStore(draft.subscribe, () => draft.typed() !== typedFirst);
  const { remember } = clock;
  const key = remember === undefined ? null : `wait.${remember}`;
  const [kept] = useState(() => key !== null && readPreference(key, isStopped) === true);
  const [waited, setWaited] = useState(false);
  const stopped = typed || kept || waited || clock.touches !== touchedFirst;
  useEffect(() => {
    if (stopped && key !== null && seconds !== null) {
      writePreference(key, true);
    }
  }, [stopped, key, seconds]);
  const wait = (): void => {
    setWaited(true);
  };
  // Once the answer is sent the question is no longer armed (its answer is on its way), so the count leaves with it.
  const running = seconds !== null && clock.armed && !stopped;
  const now = useNow(running, TICK_MS);
  const span = seconds === null ? null : decideWindow(clock.at, seconds, shown);
  const left = span === null ? 0 : secondsLeft(span.deadline, now);
  const [first] = useState(() => (span === null ? 0 : secondsLeft(span.deadline, shown)));
  const due = running && left === 0;
  const { confirm, armed } = clock;

  // At zero the log is read afresh first, so a question another page answered meanwhile is not answered again.
  useEffect(() => {
    if (!due || asked.current) {
      return;
    }
    asked.current = true;
    void confirm().then(() => {
      setConfirmed(true);
    });
  }, [due, confirm]);

  // The render after that read holds the log as it now is: the answer goes only where the question is still open.
  useEffect(() => {
    if (confirmed && !sent.current && armed && !stopped && !(key !== null && readPreference(key, isStopped) === true)) {
      sent.current = true;
      onDecide();
    }
  }, [confirmed, armed, stopped, onDecide, key]);

  if (span === null || !armed) {
    return { phase: 'off', wait };
  }
  if (stopped) {
    return { phase: 'waiting', wait };
  }
  return { phase: 'counting', left, first, span: span.span, elapsed: span.span - (span.deadline - shown), wait };
}

/** Props of {@link Countdown}. */
interface CountdownProps {
  /** The event's `decide_seconds`, or `null` for a question or card that waits however long. */
  seconds: number | null;
  /** What the conversation says of it. */
  clock: DecideClock;
  /** What will be sent, in the person's words. */
  what: string;
  /** Sends what pressing the recommended answer, or the untouched card's button, sends. */
  onDecide: () => void;
}

/**
 * Counts down a question or card, answers it for the person at zero, and renders the count: the
 * dial and the seconds left, or "Waiting for you" once stopped. It stands where it is drawn.
 *
 * @param props The component's props.
 * @returns The line, or nothing where nothing counts.
 */
export function Countdown({ seconds, clock, what, onDecide }: CountdownProps) {
  const view = useDecide(seconds, clock, onDecide);
  const reduced = useReducedMotion();
  if (view.phase === 'off') {
    return null;
  }
  if (view.phase === 'waiting') {
    return (
      <p className="decide-line" data-phase="waiting" role="status">
        {WAITING_TEXT}
      </p>
    );
  }
  return (
    <p className="decide-line" data-phase="counting">
      {reduced ? null : (
        <span
          className="decide-dial"
          aria-hidden="true"
          style={{ '--decide-span': `${view.span}ms`, '--decide-delay': `${-Math.max(0, view.elapsed)}ms` }}
        />
      )}
      <span aria-hidden="true" className="decide-what">
        {countdownText(what, view.left)}
      </span>
      <span className="sr-only" aria-live="polite">
        {spokenText(what, view.left, view.first)}
      </span>
      <button type="button" className="decide-wait" onClick={view.wait}>
        Wait
      </button>
    </p>
  );
}
