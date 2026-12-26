/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A project's Growth as the panel and the dashboard show it: the overview read from the control
 * plane, and the writes the page makes itself (the plan, Pause, and Refresh).
 *
 * It is read as the project opens, each time the person comes back to the window, once a turn of the
 * project ends (the agent may have posted, read, or written a theory), and when the dashboard opens;
 * never on a timer. A read that fails leaves the last one in place, with the reason beside it. An
 * answer is taken only where no later one was asked for, so a slow one never replaces a newer; a
 * write's answer is the newest. A control plane from before these routes answers 404, and then the
 * project shows no Growth at all.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { isMissing, type ControlPlane } from '../../lib/api';
import type { GrowthOverview, GrowthPlanFields } from '../../lib/growth';
import { connected } from '../useAccount';

/** What of a project's growth has been read. */
interface Held {
  /** The project. */
  projectId: string;
  /** The overview, or `null` until one is read. */
  overview: GrowthOverview | null;
  /** What the last read rejected with, or `null` where it went through. */
  error: unknown;
  /** Whether the control plane does not serve the routes. */
  missing: boolean;
}

/** A project's growth, and the actions over it. */
export interface Growth {
  /** The overview, or `null` until one is read. */
  overview: GrowthOverview | null;
  /** What the last read rejected with, or `null` where it went through. */
  error: unknown;
  /** Whether the control plane does not serve the routes. */
  missing: boolean;
  /** Reads the overview again; settles once it has, either way. */
  reload: () => Promise<void>;
  /** Saves the plan. Rejects with an `ApiError`, 400 saying what is wrong, 403 where `auto` is not open. */
  savePlan: (plan: GrowthPlanFields) => Promise<void>;
  /** Holds or releases the plan. Rejects with an `ApiError`. */
  pause: (paused: boolean) => Promise<void>;
  /** Reads the posts' numbers afresh. Rejects with an `ApiError`, 409 with no account to read through. */
  refresh: () => Promise<void>;
}

/**
 * Starts a project's state with nothing read.
 *
 * @param projectId The project.
 * @returns The state.
 */
function nothing(projectId: string): Held {
  return { projectId, overview: null, error: null, missing: false };
}

/**
 * Reads a project's growth.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param projectId The open project.
 * @param running Whether a turn of the project is running, whose end reads it again.
 * @returns The project's growth.
 */
export function useGrowth(client: ControlPlane | null, projectId: string, running: boolean): Growth {
  const [held, setHeld] = useState<Held>(() => nothing(projectId));
  const asked = useRef(0);

  /**
   * Takes an answer of the control plane, where no later one was asked for meanwhile.
   *
   * @param ask The request the answer is of.
   * @param overview The overview, or `null` where it failed.
   * @param error What it rejected with, or `null`.
   */
  const take = useCallback(
    (ask: number, overview: GrowthOverview | null, error: unknown): void => {
      if (ask !== asked.current) {
        return;
      }
      setHeld((previous) => {
        const base = previous.projectId === projectId ? previous : nothing(projectId);
        return overview === null
          ? { ...base, error, missing: isMissing(error) }
          : { projectId, overview, error: null, missing: false };
      });
    },
    [projectId],
  );

  const reload = useCallback(async (): Promise<void> => {
    asked.current += 1;
    const ask = asked.current;
    try {
      take(ask, await connected(client).growth(projectId), null);
    } catch (failure) {
      take(ask, null, failure);
    }
  }, [client, projectId, take]);

  /**
   * Makes a write that answers the overview.
   *
   * @param send The request. Rejects with an `ApiError`, which the caller shows.
   */
  const write = useCallback(
    async (send: (plane: ControlPlane) => Promise<GrowthOverview>): Promise<void> => {
      asked.current += 1;
      const ask = asked.current;
      take(ask, await send(connected(client)), null);
    },
    [client, take],
  );

  const reads = client !== null;
  useEffect(() => {
    if (!reads) {
      return;
    }
    void reload();
    const onFocus = (): void => {
      void reload();
    };
    window.addEventListener('focus', onFocus);
    return () => {
      window.removeEventListener('focus', onFocus);
    };
  }, [reads, reload]);

  const wasRunning = useRef(running);
  useEffect(() => {
    if (wasRunning.current && !running && reads) {
      void reload();
    }
    wasRunning.current = running;
  }, [running, reads, reload]);

  const mine = held.projectId === projectId ? held : nothing(projectId);
  return {
    overview: mine.overview,
    error: mine.error,
    missing: mine.missing,
    reload,
    savePlan: useCallback(
      (plan: GrowthPlanFields) => write((plane) => plane.saveGrowthPlan(projectId, plan)),
      [write, projectId],
    ),
    pause: useCallback((paused: boolean) => write((plane) => plane.pauseGrowth(projectId, paused)), [write, projectId]),
    refresh: useCallback(() => write((plane) => plane.refreshGrowth(projectId)), [write, projectId]),
  };
}
