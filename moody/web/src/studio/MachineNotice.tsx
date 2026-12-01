/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The quiet line atop the Screen that says when the machine on it stops or restarts on its own.
 *
 * A machine stops once nobody has used it for a while, and restarts at the longest it runs at a
 * stretch (`Session.limit_at`), its work kept and reopened either way. Neither is worth a dialog
 * over the stream the person is looking at: like a streaming service's "still watching?", the
 * Screen says it in one low-contrast line, in the last {@link IDLE_WARNING_MS} before an idle stop,
 * with "I'm here" to count as use, and in the last {@link LIMIT_WARNING_MS} before a restart, which
 * nothing defers. Where both are near, the one that comes first is said.
 *
 * The clock is read from its own route (`ControlPlane.engineClock`), never by listing the engines
 * again: a listing mints the stream links, and minting one counts as use of the machine, so a page
 * that polled it would keep every machine it shows running. It is read every
 * {@link SLOW_READ_MS} while the tab is visible, every {@link FAST_READ_MS} once a stop is near so
 * the line follows use made inside the stream, which this page cannot see, and at once when the
 * tab comes back. A read refused because the engine no longer runs is the page's cue to list the
 * engines again (`onGone`): that is how it learns the machine stopped, or that a restarted one took
 * its place.
 *
 * The countdown ticks in the line but not in what a screen reader hears: the live region says the
 * notice once, as it appears, in words that do not change every second.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, type EngineClock, type Session } from '../lib/api';
import { clock as countdown, timestamp } from '../lib/format';
import { useNow } from './hooks';

/** How long before an idle stop the line appears. */
const IDLE_WARNING_MS = 2 * 60_000;
/** How long before a restart at the limit the line appears. */
const LIMIT_WARNING_MS = 10 * 60_000;
/** How often the clock is read while nothing is near. */
const SLOW_READ_MS = 30_000;
/** How often it is read once a stop is near. */
const FAST_READ_MS = 5_000;
/** How far ahead of the line's appearing the reads quicken, so it appears on time. */
const FAST_WINDOW_MS = IDLE_WARNING_MS + SLOW_READ_MS;

/** Props of {@link MachineNotice}. */
interface MachineNoticeProps {
  /** The running engine on screen, whose machine it is. */
  engine: Session;
  /** Reads the engine's clock; rejects with an `ApiError`. */
  read: (engineId: string) => Promise<EngineClock>;
  /** Counts as use of the engine and reads its clock again; rejects with an `ApiError`. */
  keep: (engineId: string) => Promise<EngineClock>;
  /** Lists the engines again, once the engine is found to be no longer running. */
  onGone: () => void;
}

/** What the line says, or nothing. */
interface Notice {
  /** The line, with its countdown. */
  text: string;
  /** What a screen reader hears, which does not tick. */
  spoken: string;
  /** Whether "I'm here" is offered, which only an idle stop can be put off by. */
  canKeep: boolean;
}

/**
 * Whether a refusal says the engine no longer runs.
 *
 * @param failure What a read rejected with.
 * @returns `true` for the control plane's 404 or 409.
 */
function isGone(failure: unknown): boolean {
  return failure instanceof ApiError && (failure.status === 404 || failure.status === 409);
}

/**
 * Reads a running engine's clock on its schedule, and puts its idle stop off on request.
 *
 * @param engineId The engine; a change of engine is a new component (keyed by it), so the clock
 *   starts unread.
 * @param read Reads the clock.
 * @param keep Counts as use and reads it again.
 * @param onGone Called once the engine is found to be no longer running.
 * @returns The clock as last read (`null` before the first read), whether a keep is under way, and
 *   the keep itself.
 */
function useEngineClock(
  engineId: string,
  read: (engineId: string) => Promise<EngineClock>,
  keep: (engineId: string) => Promise<EngineClock>,
  onGone: () => void,
): { clock: EngineClock | null; keeping: boolean; stay: () => void } {
  const [clock, setClock] = useState<EngineClock | null>(null);
  const [keeping, setKeeping] = useState(false);
  // The callbacks as last given, so a caller's new function on each render does not restart the reads.
  const latest = useRef({ read, keep, onGone });
  useEffect(() => {
    latest.current = { read, keep, onGone };
  });

  useEffect(() => {
    let canceled = false;
    let timer = 0;
    const schedule = (delay: number): void => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        void tick();
      }, delay);
    };
    const tick = async (): Promise<void> => {
      if (document.visibilityState !== 'visible') {
        // Read again as the tab comes back (onVisibility), not on a timer nobody sees.
        return;
      }
      try {
        const next = await latest.current.read(engineId);
        if (canceled) {
          return;
        }
        setClock(next);
        const stop = timestamp(next.idle_stop_at);
        schedule(stop !== null && stop - Date.now() <= FAST_WINDOW_MS ? FAST_READ_MS : SLOW_READ_MS);
      } catch (failure) {
        if (canceled) {
          return;
        }
        if (isGone(failure)) {
          setClock(null);
          latest.current.onGone();
          return;
        }
        schedule(SLOW_READ_MS);
      }
    };
    const onVisibility = (): void => {
      if (document.visibilityState === 'visible') {
        window.clearTimeout(timer);
        void tick();
      }
    };
    void tick();
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      canceled = true;
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [engineId]);

  const stay = useCallback((): void => {
    setKeeping(true);
    latest.current
      .keep(engineId)
      .then(setClock)
      .catch((failure: unknown) => {
        if (isGone(failure)) {
          latest.current.onGone();
        }
      })
      .finally(() => {
        setKeeping(false);
      });
  }, [engineId]);

  return { clock, keeping, stay };
}

/**
 * Words the line for a clock at a moment, or nothing where no stop is near.
 *
 * @param clock The clock as last read.
 * @param engine The engine, whose start gives the limit's length in hours.
 * @param now The moment.
 * @returns The notice, or `null`.
 */
function noticeFor(clock: EngineClock, engine: Session, now: number): Notice | null {
  const stop = timestamp(clock.idle_stop_at);
  const limit = timestamp(clock.limit_at ?? engine.limit_at ?? null);
  const stopNear = stop !== null && stop - now <= IDLE_WARNING_MS;
  const limitNear = limit !== null && limit - now <= LIMIT_WARNING_MS;
  if (stopNear && !(limitNear && limit < stop)) {
    const left = stop - now;
    return {
      text:
        left > 0
          ? `Still there? Stopping in ${countdown(left)} to save credits. Your work is kept.`
          : 'Stopping to save credits. Your work is kept.',
      spoken: 'Still there? This machine stops in under two minutes to save credits. Your work is kept.',
      canKeep: true,
    };
  }
  if (limitNear) {
    const left = limit - now;
    const started = timestamp(engine.started_at);
    const hours = started === null ? null : Math.round((limit - started) / 3_600_000);
    const stretch = hours === null || hours < 1 ? '' : `: machines run ${hours} hours at a stretch`;
    return {
      text:
        left > 0
          ? `Restarting in ${Math.ceil(left / 60_000)} min${stretch}. Your work is kept.`
          : 'Restarting now. Your work is kept.',
      spoken: `This machine restarts in a few minutes${stretch}. Your work is kept.`,
      canKeep: false,
    };
  }
  return null;
}

/**
 * Renders the line atop the Screen for the machine on it: nothing while no stop is near, and the
 * live region a screen reader hears it through, which is always there so its appearing is heard.
 * Keyed by the engine where it is used, so another engine on screen starts with its clock unread.
 *
 * @param props The component's props.
 * @returns The line.
 */
export function MachineNotice({ engine, read, keep, onGone }: MachineNoticeProps) {
  const { clock, keeping, stay } = useEngineClock(engine.id, read, keep, onGone);
  const now = useNow(clock !== null);
  const notice = clock === null ? null : noticeFor(clock, engine, now);

  return (
    <>
      <span className="sr-only" role="status">
        {notice?.spoken ?? ''}
      </span>
      {notice === null ? null : (
        <p className="machine-notice">
          <span className="dot dot-warn flex-none" aria-hidden="true" />
          <span className="min-w-0 flex-1 tabular-nums" aria-hidden="true">
            {notice.text}
          </span>
          {notice.canKeep ? (
            <button type="button" className="link flex-none" disabled={keeping} onClick={stay}>
              I’m here
            </button>
          ) : null}
        </p>
      )}
    </>
  );
}
